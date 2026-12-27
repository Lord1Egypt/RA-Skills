#!/usr/bin/env python3
"""testimonial-collector: turn a customer list into a review-asking system.

Given a CSV of recent customers, the tool decides who to ask for a review,
when, and what to say. It drafts one short, personal ask per customer and
tracks asks and follow-ups so nobody is asked twice.

Standard library only. No network. The input CSV is never overwritten.

Input columns (header names are case-insensitive):
  required : customer_id, name, service, service_date
  optional : email, phone, channel, satisfaction, last_asked_at,
             asked_count, opted_out, review_left
  - service_date / last_asked_at accept ISO 8601, "DD/MM/YYYY" (day-first)
    and "DD Mon YYYY". Naive dates are treated as business-local dates.
  - channel is email or sms (default email).
  - satisfaction is happy / neutral / unhappy / unknown (default unknown).
  - asked_count is how many times the customer has already been asked.
  - opted_out and review_left are 1/0, true/false, yes/no.

Rules (all constants below, all tested):
  - ASK NOW: service 2-30 days ago, never asked, not opted out, no review
    left, satisfaction is not unhappy.
  - FOLLOW UP: asked once, 7+ days since the ask, still no review, service
    within 90 days. One follow-up only.
  - WAIT: service less than 2 days ago (too soon; the memory is fresh but
    the job may not be finished).
  - RECOVERY: satisfaction is unhappy. No review ask. A service-recovery
    check-in instead, then a review ask like everyone else once the issue
    is marked resolved (which this tool cannot do; the business marks it).
  - DONE: review already left, or asked twice already.
  - TOO LATE: service more than 90 days ago and never asked.
  - DO NOT ASK: opted out.

Compliance (see docs/compliance.md): the tool asks every served customer.
Satisfaction changes WHEN and HOW the ask goes out, never WHETHER a customer
gets asked. No incentives, no star-rating asks, no drafted reviews, no
on-premises pressure. The drafts ask for an honest review and nothing else.
"""

import argparse
import csv
import json
import sys
from datetime import date, datetime, timedelta

VERSION = "0.1.0"

PRIME_MIN_DAYS = 2        # wait this long after service before asking
ASK_UNTIL_DAYS = 30       # ask window ends this many days after service
FOLLOW_UP_AFTER_DAYS = 7  # one polite follow-up this long after the ask
MAX_ASKS = 2              # ask + one follow-up, then stop
STALE_DAYS = 90           # never ask for service older than this
# BrightLocal Local Consumer Review Survey 2026 (1,002 US adults):
# 83% of consumers who were asked left a review; 28% say they always
# leave one when asked. Used only as a labelled estimate, never a promise.
FOLLOW_THROUGH_SCENARIO = 0.83
FOLLOW_THROUGH_FLOOR = 0.28

_STRPTIME_FORMATS = (
    "%d/%m/%Y",
    "%Y/%m/%d",
    "%d %b %Y",
    "%d %B %Y",
)

TIERS = ("ASK NOW", "FOLLOW UP", "WAIT", "RECOVERY", "DONE", "TOO LATE",
         "DO NOT ASK")


class CollectorError(Exception):
    """A problem with the input that stops the run."""


def _parse_bool(raw):
    raw = (raw or "").strip().lower()
    if raw in ("", "0", "false", "no", "n"):
        return False
    if raw in ("1", "true", "yes", "y"):
        return True
    raise ValueError("unrecognised yes/no value: %r" % raw)


def parse_date(raw):
    """Parse one date string into a datetime.date (None for blank).

    Raises ValueError for an unparseable non-blank value.
    """
    raw = (raw or "").strip()
    if not raw:
        return None
    candidate = raw[:-1] + "+00:00" if raw.endswith(("Z", "z")) else raw
    try:
        parsed = datetime.fromisoformat(candidate)
        return parsed.date()
    except ValueError:
        pass
    for fmt in _STRPTIME_FORMATS:
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    raise ValueError("unrecognised date: %r" % raw)


def parse_satisfaction(raw):
    value = (raw or "").strip().lower()
    if value in ("", "unknown", "n/a", "na"):
        return "unknown"
    if value in ("happy", "satisfied", "positive", "5", "4"):
        return "happy"
    if value in ("neutral", "ok", "okay", "3"):
        return "neutral"
    if value in ("unhappy", "unsatisfied", "negative", "1", "2"):
        return "unhappy"
    raise ValueError("unrecognised satisfaction value: %r" % raw)


def parse_channel(raw):
    value = (raw or "").strip().lower()
    if value in ("", "email"):
        return "email"
    if value in ("sms", "text", "whatsapp"):
        return "sms"
    raise ValueError("unrecognised channel: %r (use email or sms)" % raw)


def _parse_int(raw, field):
    raw = (raw or "").strip()
    if raw == "":
        return 0
    value = int(raw)
    if value < 0:
        raise ValueError("%s cannot be negative: %r" % (field, raw))
    return value


def load_csv(path):
    """Load and validate the customers CSV.

    Returns (customers, problems) where problems lists human-readable lines
    for rows that could not be used.
    """
    try:
        handle = open(path, newline="", encoding="utf-8-sig")
    except OSError as exc:
        raise CollectorError("cannot read %s: %s" % (path, exc))
    with handle:
        try:
            rows = list(csv.DictReader(handle))
        except csv.Error as exc:
            raise CollectorError("cannot parse %s as CSV: %s" % (path, exc))
    if not rows:
        raise CollectorError("no data rows in %s" % path)

    headers = {}
    for key in rows[0].keys():
        if key is None:
            continue
        headers[key.strip().lower()] = key
    missing = [c for c in ("customer_id", "name", "service", "service_date")
               if c not in headers]
    if missing:
        raise CollectorError(
            "missing required column(s): %s (found: %s)"
            % (", ".join(missing), ", ".join(sorted(headers))))

    def cell(row, name):
        key = headers.get(name)
        if key is None:
            return ""
        value = row.get(key)
        return "" if value is None else str(value)

    customers, problems = [], []
    seen_ids = set()
    for index, row in enumerate(rows, start=2):  # line 1 is the header
        customer_id = cell(row, "customer_id").strip()
        if not customer_id:
            problems.append("line %d: skipped - empty customer_id" % index)
            continue
        if customer_id in seen_ids:
            problems.append(
                "line %d: skipped - duplicate customer_id %r (counted once)"
                % (index, customer_id))
            continue
        seen_ids.add(customer_id)
        try:
            service_date = parse_date(cell(row, "service_date"))
            if service_date is None:
                raise ValueError("missing service_date")
            last_asked = parse_date(cell(row, "last_asked_at"))
            satisfaction = parse_satisfaction(cell(row, "satisfaction"))
            channel = parse_channel(cell(row, "channel"))
            asked_count = _parse_int(cell(row, "asked_count"), "asked_count")
            opted_out = _parse_bool(cell(row, "opted_out"))
            review_left = _parse_bool(cell(row, "review_left"))
        except ValueError as exc:
            problems.append("line %d: skipped - %s" % (index, exc))
            continue
        customers.append({
            "customer_id": customer_id,
            "name": cell(row, "name").strip(),
            "first_name": cell(row, "name").strip().split()[0]
                          if cell(row, "name").strip() else "there",
            "service": cell(row, "service").strip(),
            "service_date": service_date,
            "email": cell(row, "email").strip(),
            "phone": cell(row, "phone").strip(),
            "channel": channel,
            "satisfaction": satisfaction,
            "last_asked_at": last_asked,
            "asked_count": asked_count,
            "opted_out": opted_out,
            "review_left": review_left,
        })
    if not customers:
        raise CollectorError(
            "no usable rows in %s (%d problem(s))" % (path, len(problems)))
    return customers, problems


def readiness_score(customer, as_of):
    """Score 0-100 for ordering inside ASK NOW. Higher means ask first.

    Recent service scores highest; the score falls to zero at the end of
    the ask window. Satisfaction never enters the score (no gating).
    """
    age = (as_of - customer["service_date"]).days
    if age < PRIME_MIN_DAYS or age > ASK_UNTIL_DAYS:
        return 0
    span = ASK_UNTIL_DAYS - PRIME_MIN_DAYS
    return round(100 * (ASK_UNTIL_DAYS - age) / span)


def tier(customer, as_of):
    """Assign a customer to one tier. See the module docstring for rules."""
    if customer["opted_out"]:
        return "DO NOT ASK"
    if customer["review_left"] or customer["asked_count"] >= MAX_ASKS:
        return "DONE"
    age = (as_of - customer["service_date"]).days
    if age < 0:
        return "WAIT"  # service date is in the future; bad data, wait
    if customer["satisfaction"] == "unhappy":
        return "RECOVERY"
    if customer["asked_count"] >= 1:
        if (customer["last_asked_at"] is not None
                and (as_of - customer["last_asked_at"]).days
                >= FOLLOW_UP_AFTER_DAYS
                and age <= STALE_DAYS):
            return "FOLLOW UP"
        return "WAIT"
    if age < PRIME_MIN_DAYS:
        return "WAIT"
    if age <= ASK_UNTIL_DAYS:
        return "ASK NOW"
    if age <= STALE_DAYS:
        return "WAIT"  # missed the prime window but not stale yet
    return "TOO LATE"


def draft_ask(customer, business_name, review_link, tier_name):
    """Draft one short, personal ask. Never a drafted review.

    The message names the customer, the service and the date, asks for an
    honest review, and gives one link. No incentive, no star rating, no
    pressure. SMS drafts are shorter than email drafts.
    """
    service_date = customer["service_date"].strftime("%d %B %Y")
    if tier_name == "FOLLOW UP":
        if customer["channel"] == "sms":
            return (
                "Hi %s, just a gentle nudge - if you had a moment to share "
                "how your %s went on %s, it would really help. Here is the "
                "link: %s No worries at all if not."
                % (customer["first_name"], customer["service"], service_date,
                   review_link))
        return (
            "Hi %s,\n\nJust a gentle follow-up - if you had a moment to "
            "share how your %s went on %s, it would really help other "
            "people find us.\n\nYou can leave it here: %s\n\nNo worries "
            "at all if not. Thanks either way.\n\n%s"
            % (customer["first_name"], customer["service"], service_date,
               review_link, business_name))
    if tier_name == "RECOVERY":
        return (
            "Hi %s,\n\nWe noticed your %s on %s did not go as hoped, and "
            "we would like to make it right. Could you tell us what went "
            "wrong, so we can fix it? Reply to this message and we will "
            "sort it out personally.\n\n%s"
            % (customer["first_name"], customer["service"], service_date,
               business_name))
    if customer["channel"] == "sms":
        return (
            "Hi %s, thanks for choosing %s for your %s on %s. If you had "
            "a moment, would you share an honest review of how it went? "
            "It takes about a minute: %s"
            % (customer["first_name"], business_name, customer["service"],
               service_date, review_link))
    return (
        "Hi %s,\n\nThanks for choosing %s for your %s on %s. If you had "
        "a moment, would you share an honest review of how it went? It "
        "takes about a minute, and it helps other people decide with "
        "confidence.\n\nYou can leave it here: %s\n\nThank you.\n\n%s"
        % (customer["first_name"], business_name, customer["service"],
           service_date, review_link, business_name))


def collect(customers, problems, as_of, business_name, review_link):
    """Run the collection plan. Returns a dict of results (JSON-safe)."""
    for customer in customers:
        customer["tier"] = tier(customer, as_of)
        customer["score"] = readiness_score(customer, as_of)
        customer["age_days"] = (as_of - customer["service_date"]).days
        if customer["tier"] in ("ASK NOW", "FOLLOW UP", "RECOVERY"):
            customer["draft"] = draft_ask(
                customer, business_name, review_link, customer["tier"])
        else:
            customer["draft"] = None

    counts = {name: 0 for name in TIERS}
    for customer in customers:
        counts[customer["tier"]] += 1

    ask_now = sorted(
        (c for c in customers if c["tier"] == "ASK NOW"),
        key=lambda c: -c["score"])
    follow_up = sorted(
        (c for c in customers if c["tier"] == "FOLLOW UP"),
        key=lambda c: c["last_asked_at"] or date.min)
    recovery = [c for c in customers if c["tier"] == "RECOVERY"]

    to_ask = len(ask_now) + len(follow_up)
    expected_low = round(to_ask * FOLLOW_THROUGH_FLOOR)
    expected_high = round(to_ask * FOLLOW_THROUGH_SCENARIO)

    def public(customer):
        return {
            "customer_id": customer["customer_id"],
            "name": customer["name"],
            "service": customer["service"],
            "service_date": customer["service_date"].isoformat(),
            "age_days": customer["age_days"],
            "channel": customer["channel"],
            "satisfaction": customer["satisfaction"],
            "tier": customer["tier"],
            "score": customer["score"],
            "draft": customer["draft"],
        }

    return {
        "version": VERSION,
        "as_of": as_of.isoformat(),
        "customers_total": len(customers),
        "counts": counts,
        "to_ask": to_ask,
        "expected_reviews_low": expected_low,
        "expected_reviews_high": expected_high,
        "follow_through_floor": FOLLOW_THROUGH_FLOOR,
        "follow_through_scenario": FOLLOW_THROUGH_SCENARIO,
        "ask_now": [public(c) for c in ask_now],
        "follow_up": [public(c) for c in follow_up],
        "recovery": [public(c) for c in recovery],
        "row_problems": problems,
        "business_name": business_name,
    }


def _fmt_list(items, fields):
    lines = []
    for item in items:
        lines.append("- " + fields(item))
    return lines


def render_markdown(result):
    """Render the collection plan as a plain-English Markdown report."""
    lines = []
    lines.append("# Testimonial collection plan")
    lines.append("")
    lines.append("Snapshot: %s - %d customers."
                 % (result["as_of"], result["customers_total"]))
    lines.append("")
    lines.append("## Who to contact this week")
    lines.append("")
    lines.append("| Tier | Customers | What it means |")
    lines.append("|---|---|---|")
    lines.append("| ASK NOW | %d | Ask now, in score order |"
                 % result["counts"]["ASK NOW"])
    lines.append("| FOLLOW UP | %d | One polite reminder, then stop |"
                 % result["counts"]["FOLLOW UP"])
    lines.append("| WAIT | %d | Too soon, or between asks |"
                 % result["counts"]["WAIT"])
    lines.append("| RECOVERY | %d | Make it right first, no review ask |"
                 % result["counts"]["RECOVERY"])
    lines.append("| DONE | %d | Review left, or already asked twice |"
                 % result["counts"]["DONE"])
    lines.append("| TOO LATE | %d | Service was over 90 days ago |"
                 % result["counts"]["TOO LATE"])
    lines.append("| DO NOT ASK | %d | Opted out |"
                 % result["counts"]["DO NOT ASK"])
    lines.append("")
    lines.append("## Expected reviews (survey-based estimate, not a promise)")
    lines.append("")
    lines.append("Asking %d customers. BrightLocal's Local Consumer Review "
                 "Survey 2026 (1,002 US adults, self-reported) found 28%% "
                 "of consumers always leave a review when asked, and 83%% "
                 "of those asked went on to leave one. On that basis, "
                 "expect roughly **%d to %d reviews** from this round. "
                 "Your real follow-through depends on your business, your "
                 "channel and your ask."
                 % (result["to_ask"], result["expected_reviews_low"],
                    result["expected_reviews_high"]))
    lines.append("")
    for heading, key in (("Ask now", "ask_now"),
                         ("Follow up", "follow_up"),
                         ("Recovery first", "recovery")):
        items = result[key]
        if not items:
            continue
        lines.append("## %s (%d)" % (heading, len(items)))
        lines.append("")
        for item in items:
            lines.append("### %s - %s, %s (%d days ago, score %d)"
                         % (item["name"], item["service"],
                            item["service_date"], item["age_days"],
                            item["score"]))
            lines.append("")
            lines.append("```")
            lines.append(item["draft"])
            lines.append("```")
            lines.append("")
    lines.append("## What this plan does not do")
    lines.append("")
    lines.append("- It does not send anything. You send each ask yourself, "
                 "in your own email or SMS tool.")
    lines.append("- It does not gate by happiness. Every served customer "
                 "gets asked; unhappy customers get a recovery message "
                 "first, then the same ask as everyone else.")
    lines.append("- It never offers an incentive, never asks for a star "
                 "rating, and never drafts the review itself.")
    if result["row_problems"]:
        lines.append("")
        lines.append("## Rows that could not be used (%d)"
                     % len(result["row_problems"]))
        lines.append("")
        for problem in result["row_problems"]:
            lines.append("- %s" % problem)
        lines.append("")
    return "\n".join(lines) + "\n"


def tracking_rows(result):
    """Rows for the tracking CSV: the input, plus tier, score and draft.

    The caller writes this to a NEW file, never over the input.
    """
    rows = []
    for group in ("ask_now", "follow_up", "recovery"):
        for item in result[group]:
            rows.append({
                "customer_id": item["customer_id"],
                "name": item["name"],
                "service": item["service"],
                "service_date": item["service_date"],
                "channel": item["channel"],
                "tier": item["tier"],
                "score": item["score"],
                "draft": item["draft"] or "",
            })
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Pick who to ask for a review, draft the ask, track it.")
    parser.add_argument("csv", help="customers CSV: customer_id, name, "
                        "service, service_date, channel, satisfaction, "
                        "last_asked_at, asked_count, opted_out, review_left")
    parser.add_argument("--business", required=True,
                        help="business name, used in every draft")
    parser.add_argument("--review-link", required=True,
                        help="the direct review link to put in every ask, "
                             "e.g. a Google review short link")
    parser.add_argument("--as-of", default=None,
                        help="snapshot date, e.g. '2026-11-12' "
                             "(default: today)")
    parser.add_argument("--out", default=None,
                        help="write the Markdown plan to this file")
    parser.add_argument("--tracking", default=None,
                        help="write the tracking CSV (asks + drafts) to "
                             "this file, never the input file")
    parser.add_argument("--json", action="store_true",
                        help="print machine-readable JSON instead of Markdown")
    parser.add_argument("--version", action="version",
                        version="testimonial-collector %s" % VERSION)
    args = parser.parse_args(argv)

    try:
        if args.as_of:
            as_of = parse_date(args.as_of)
            if as_of is None:
                raise CollectorError(
                    "cannot parse --as-of %r" % args.as_of)
        else:
            as_of = date.today()
        if args.tracking and args.tracking == args.csv:
            raise CollectorError(
                "--tracking must not be the input file; the input is "
                "read-only")
        customers, problems = load_csv(args.csv)
    except CollectorError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    result = collect(customers, problems, as_of, args.business,
                     args.review_link)
    if args.json:
        text = json.dumps(result, indent=2, default=str)
    else:
        text = render_markdown(result)
    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8") as handle:
                handle.write(text)
        except OSError as exc:
            print("error: cannot write %s: %s" % (args.out, exc),
                  file=sys.stderr)
            return 2
        print("plan written to %s" % args.out)
    else:
        print(text, end="")
    if args.tracking:
        try:
            with open(args.tracking, "w", newline="",
                      encoding="utf-8") as handle:
                writer = csv.DictWriter(
                    handle, fieldnames=["customer_id", "name", "service",
                                        "service_date", "channel", "tier",
                                        "score", "draft"])
                writer.writeheader()
                writer.writerows(tracking_rows(result))
        except OSError as exc:
            print("error: cannot write %s: %s" % (args.tracking, exc),
                  file=sys.stderr)
            return 2
        print("tracking written to %s" % args.tracking)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
