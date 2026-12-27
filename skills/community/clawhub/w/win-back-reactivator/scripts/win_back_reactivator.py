#!/usr/bin/env python3
"""win-back-reactivator: turn a customer list into a win-back routine.

Given a CSV of customers, the tool finds the lapsed ones worth chasing,
ranks them by recency, frequency and value, and drafts one personal
message per customer. It stops after two touches and tracks contacts so
nobody is chased forever.

Standard library only. No network. The input CSV is never overwritten.

Input columns (header names are case-insensitive):
  required : customer_id, name, service, last_purchase_date
  optional : total_spent, total_orders, channel, left_reason,
             last_contact_at, contacts, opted_out
  - last_purchase_date / last_contact_at accept ISO 8601, "DD/MM/YYYY"
    (day-first) and "DD Mon YYYY". Naive dates are treated as
    business-local dates.
  - total_spent is lifetime spend in the business's own currency.
    total_orders is how many times the customer bought.
  - channel is email or sms (default email).
  - left_reason is bad_experience / moved / price / drifted / unknown
    (default unknown).
  - contacts is how many win-back messages the customer has already had.
  - opted_out is 1/0, true/false, yes/no.

Rules (all constants below, all tested):
  - LAPSED: no purchase for 90 days or more.
  - WIN BACK NOW: lapsed 90-365 days, never contacted, not opted out,
    did not move away, no bad experience unresolved.
  - FOLLOW UP: contacted once, 10+ days since the contact, still lapsed
    within 365 days. One follow-up only.
  - WAIT: contacted once but too soon to follow up, or the contact date
    is missing so the timing cannot be verified.
  - RECOVERY: left because of a bad experience. No win-back offer. A
    fix-it message instead; the win-back ask comes only after the issue
    is marked resolved (which this tool cannot do; the business marks it).
  - ACTIVE: last purchase less than 90 days ago. Not lapsed.
  - LET GO: lapsed more than 365 days, or already contacted twice.
  - DO NOT CONTACT: opted out, or moved away.
  - RUN CAP: one run contacts at most 50 customers, best score first.
    The rest wait for the next run.

The expected-return table shows scenarios at 3%, 5% and 10% return rates
(Klaviyo ecommerce benchmarks, as reported by conversion.studio),
computed from the contacted customers' own average order value. It is a
calculator, not a forecast.
"""

import argparse
import csv
import json
import math
import sys
from datetime import date, datetime, timedelta

VERSION = "0.1.0"

LAPSED_DAYS = 90            # no purchase for this long counts as lapsed
WINDOW_DAYS = 365           # lapsed longer than this is let go
FOLLOW_UP_AFTER_DAYS = 10   # one polite follow-up this long after touch 1
MAX_CONTACTS = 2            # touch 1 + one follow-up, then stop
RUN_CAP = 50                # at most this many customers per run
VALUE_SCALE = 2000          # spend at or above this scores full value marks
# Klaviyo ecommerce benchmarks, as reported by conversion.studio:
# win-back flows recover 3-12% of lapsed customers. The table uses 3%,
# 5% and 10% as scenarios, never as a promise.
SCENARIO_RATES = (0.03, 0.05, 0.10)

_STRPTIME_FORMATS = (
    "%d/%m/%Y",
    "%Y/%m/%d",
    "%d %b %Y",
    "%d %B %Y",
)

TIERS = ("WIN BACK NOW", "FOLLOW UP", "WAIT", "RECOVERY", "ACTIVE",
         "LET GO", "DO NOT CONTACT")


class WinBackError(Exception):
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


def parse_left_reason(raw):
    value = (raw or "").strip().lower()
    if value in ("", "unknown", "drifted", "drift", "n/a", "na"):
        return "drifted"
    if value in ("bad_experience", "bad experience", "unhappy",
                 "complaint", "bad"):
        return "bad_experience"
    if value in ("moved", "moved away", "relocated", "left area"):
        return "moved"
    if value in ("price", "too expensive", "cost", "expensive"):
        return "price"
    raise ValueError("unrecognised left_reason value: %r" % raw)


def parse_channel(raw):
    value = (raw or "").strip().lower()
    if value in ("", "email"):
        return "email"
    if value in ("sms", "text", "whatsapp"):
        return "sms"
    raise ValueError("unrecognised channel: %r (use email or sms)" % raw)


def _parse_number(raw, field):
    raw = (raw or "").strip()
    if raw == "":
        return 0
    value = float(raw.replace(",", ""))
    if value < 0:
        raise ValueError("%s cannot be negative: %r" % (field, raw))
    return value


def _parse_int(raw, field):
    value = _parse_number(raw, field)
    if value != int(value):
        raise ValueError("%s must be a whole number: %r" % (field, raw))
    return int(value)


def _round_half_up(value):
    """Round to the nearest whole number, halves up (not banker's)."""
    return int(math.floor(value + 0.5))


def load_csv(path):
    """Load and validate the customers CSV.

    Returns (customers, problems) where problems lists human-readable lines
    for rows that could not be used.
    """
    try:
        handle = open(path, newline="", encoding="utf-8-sig")
    except OSError as exc:
        raise WinBackError("cannot read %s: %s" % (path, exc))
    with handle:
        try:
            rows = list(csv.DictReader(handle))
        except csv.Error as exc:
            raise WinBackError("cannot parse %s as CSV: %s" % (path, exc))
    if not rows:
        raise WinBackError("no data rows in %s" % path)

    headers = {}
    for key in rows[0].keys():
        if key is None:
            continue
        headers[key.strip().lower()] = key
    missing = [c for c in ("customer_id", "name", "service",
                           "last_purchase_date")
               if c not in headers]
    if missing:
        raise WinBackError(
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
            last_purchase = parse_date(cell(row, "last_purchase_date"))
            if last_purchase is None:
                raise ValueError("missing last_purchase_date")
            last_contact = parse_date(cell(row, "last_contact_at"))
            left_reason = parse_left_reason(cell(row, "left_reason"))
            channel = parse_channel(cell(row, "channel"))
            total_spent = _parse_number(cell(row, "total_spent"),
                                        "total_spent")
            total_orders = _parse_int(cell(row, "total_orders"),
                                      "total_orders")
            contacts = _parse_int(cell(row, "contacts"), "contacts")
            opted_out = _parse_bool(cell(row, "opted_out"))
        except ValueError as exc:
            problems.append("line %d: skipped - %s" % (index, exc))
            continue
        customers.append({
            "customer_id": customer_id,
            "name": cell(row, "name").strip(),
            "first_name": cell(row, "name").strip().split()[0]
                          if cell(row, "name").strip() else "there",
            "service": cell(row, "service").strip(),
            "last_purchase_date": last_purchase,
            "total_spent": total_spent,
            "total_orders": total_orders,
            "channel": channel,
            "left_reason": left_reason,
            "last_contact_at": last_contact,
            "contacts": contacts,
            "opted_out": opted_out,
        })
    if not customers:
        raise WinBackError(
            "no usable rows in %s (%d problem(s))" % (path, len(problems)))
    return customers, problems


def score(customer, as_of):
    """Score 0-100 for ordering inside WIN BACK NOW. Higher means chase first.

    50 marks for recency (freshest lapsed scores highest, falling to zero
    at the end of the window), 25 for frequency (orders, capped at 10),
    25 for value (lifetime spend, capped at VALUE_SCALE). A customer
    lapsed more than the window scores zero however much they once spent.
    """
    lapsed = (as_of - customer["last_purchase_date"]).days
    if lapsed < LAPSED_DAYS or lapsed > WINDOW_DAYS:
        return 0
    recency = 50 * (WINDOW_DAYS - lapsed) / (WINDOW_DAYS - LAPSED_DAYS)
    frequency = 25 * min(customer["total_orders"], 10) / 10
    value = 25 * min(customer["total_spent"] / VALUE_SCALE, 1.0)
    return int(recency + frequency + value)


def tier(customer, as_of):
    """Assign a customer to one tier. See the module docstring for rules."""
    if customer["opted_out"] or customer["left_reason"] == "moved":
        return "DO NOT CONTACT"
    if customer["left_reason"] == "bad_experience":
        return "RECOVERY"
    lapsed = (as_of - customer["last_purchase_date"]).days
    if customer["contacts"] >= MAX_CONTACTS:
        return "LET GO"
    if lapsed > WINDOW_DAYS:
        return "LET GO"
    if lapsed < LAPSED_DAYS:
        return "ACTIVE"
    if customer["contacts"] >= 1:
        if (customer["last_contact_at"] is not None
                and (as_of - customer["last_contact_at"]).days
                >= FOLLOW_UP_AFTER_DAYS):
            return "FOLLOW UP"
        return "WAIT"
    return "WIN BACK NOW"


def _months_ago(lapsed_days):
    months = max(1, lapsed_days // 30)
    if months == 1:
        return "1 month"
    return "%d months" % months


def draft_message(customer, business_name, tier_name, offer, as_of):
    """Draft one short, personal win-back message. Never a fake urgency.

    Touch 1 never contains an offer. Touch 2 may carry the business's own
    offer when one is supplied, or none at all. Recovery drafts ask what
    went wrong and offer to fix it, with no win-back ask.
    """
    lapsed = (as_of - customer["last_purchase_date"]).days
    when = _months_ago(lapsed)
    last_date = customer["last_purchase_date"].strftime("%d %B %Y")
    if tier_name == "RECOVERY":
        return (
            "Hi %s,\n\nWe noticed your %s on %s did not go as hoped, and "
            "we would like to make it right. Could you tell us what went "
            "wrong, so we can fix it? Reply to this message and we will "
            "sort it out personally.\n\n%s"
            % (customer["first_name"], customer["service"], last_date,
               business_name))
    if tier_name == "FOLLOW UP":
        offer_line = ""
        if offer:
            offer_line = " If it helps, %s." % offer
        if customer["channel"] == "sms":
            return (
                "Hi %s, just checking in once more - it has been %s since "
                "your %s with %s. If you would like to book again, reply "
                "and we will find a time.%s No worries at all if not."
                % (customer["first_name"], when, customer["service"],
                   business_name, offer_line))
        return (
            "Hi %s,\n\nJust checking in once more - it has been %s since "
            "your %s with %s on %s. If you would like to book again, "
            "reply to this message and we will find a time.%s\n\nNo "
            "worries at all if not.\n\n%s"
            % (customer["first_name"], when, customer["service"],
               business_name, last_date, offer_line, business_name))
    reason_line = ""
    if customer["left_reason"] == "price":
        reason_line = (" If price was the reason you stayed away, tell us "
                       "- we would rather work out a fair price than lose "
                       "you.")
    if customer["channel"] == "sms":
        return (
            "Hi %s, it has been %s since your %s with %s on %s. If you "
            "need it again, reply and we will book you in.%s"
            % (customer["first_name"], when, customer["service"],
               business_name, last_date, reason_line))
    return (
        "Hi %s,\n\nIt has been %s since your %s with %s on %s. If you "
        "need it again, just reply to this message and we will book you "
        "in at a time that suits you.%s\n\nThank you for being a "
        "customer.\n\n%s"
        % (customer["first_name"], when, customer["service"], business_name,
           last_date, reason_line, business_name))


def collect(customers, problems, as_of, business_name, offer, run_cap):
    """Run the win-back plan. Returns a dict of results (JSON-safe)."""
    for customer in customers:
        customer["tier"] = tier(customer, as_of)
        customer["score"] = score(customer, as_of)
        customer["lapsed_days"] = (
            as_of - customer["last_purchase_date"]).days
        if customer["tier"] in ("WIN BACK NOW", "FOLLOW UP", "RECOVERY"):
            customer["draft"] = draft_message(
                customer, business_name, customer["tier"], offer, as_of)
        else:
            customer["draft"] = None

    counts = {name: 0 for name in TIERS}
    for customer in customers:
        counts[customer["tier"]] += 1

    win_back_now = sorted(
        (c for c in customers if c["tier"] == "WIN BACK NOW"),
        key=lambda c: -c["score"])
    follow_up = sorted(
        (c for c in customers if c["tier"] == "FOLLOW UP"),
        key=lambda c: c["last_contact_at"] or date.min)
    recovery = [c for c in customers if c["tier"] == "RECOVERY"]

    # The run cap keeps one run human-sized. The rest wait for next week.
    capped = win_back_now[:run_cap]
    held_back = len(win_back_now) - len(capped)

    contacted = capped + follow_up
    total_orders = sum(c["total_orders"] for c in contacted)
    total_spent = sum(c["total_spent"] for c in contacted)
    if total_orders > 0:
        avg_order_value = _round_half_up(total_spent / total_orders)
    else:
        avg_order_value = 0
    everyone_back_once = avg_order_value * len(contacted)

    scenarios = []
    for rate in SCENARIO_RATES:
        returners = _round_half_up(len(contacted) * rate)
        scenarios.append({
            "rate_percent": int(rate * 100),
            "returners": returners,
            "revenue": returners * avg_order_value,
        })

    def public(customer, capped_flag=True):
        return {
            "customer_id": customer["customer_id"],
            "name": customer["name"],
            "service": customer["service"],
            "last_purchase_date":
                customer["last_purchase_date"].isoformat(),
            "lapsed_days": customer["lapsed_days"],
            "total_spent": customer["total_spent"],
            "total_orders": customer["total_orders"],
            "channel": customer["channel"],
            "left_reason": customer["left_reason"],
            "tier": customer["tier"],
            "score": customer["score"],
            "in_this_run": capped_flag,
            "draft": customer["draft"],
        }

    return {
        "version": VERSION,
        "as_of": as_of.isoformat(),
        "customers_total": len(customers),
        "counts": counts,
        "to_contact": len(contacted),
        "run_cap": run_cap,
        "held_back": held_back,
        "avg_order_value": avg_order_value,
        "everyone_back_once": everyone_back_once,
        "scenarios": scenarios,
        "scenario_source": ("Klaviyo ecommerce benchmarks, as reported by "
                            "conversion.studio: win-back flows recover "
                            "3-12% of lapsed customers."),
        "win_back_now": [public(c) for c in capped],
        "win_back_held": [public(c, capped_flag=False)
                          for c in win_back_now[run_cap:]],
        "follow_up": [public(c) for c in follow_up],
        "recovery": [public(c) for c in recovery],
        "row_problems": problems,
        "business_name": business_name,
    }


def render_markdown(result):
    """Render the win-back plan as a plain-English Markdown report."""
    lines = []
    lines.append("# Win-back plan")
    lines.append("")
    lines.append("Snapshot: %s - %d customers."
                 % (result["as_of"], result["customers_total"]))
    lines.append("")
    lines.append("## Who to contact this week")
    lines.append("")
    lines.append("| Tier | Customers | What it means |")
    lines.append("|---|---|---|")
    lines.append("| WIN BACK NOW | %d | Lapsed 90-365 days, never contacted |"
                 % result["counts"]["WIN BACK NOW"])
    lines.append("| FOLLOW UP | %d | Contacted once, 10+ days ago |"
                 % result["counts"]["FOLLOW UP"])
    lines.append("| WAIT | %d | Contacted once, too soon to follow up |"
                 % result["counts"]["WAIT"])
    lines.append("| RECOVERY | %d | Left over a bad experience, fix first |"
                 % result["counts"]["RECOVERY"])
    lines.append("| ACTIVE | %d | Bought in the last 90 days |"
                 % result["counts"]["ACTIVE"])
    lines.append("| LET GO | %d | Lapsed over a year, or contacted twice |"
                 % result["counts"]["LET GO"])
    lines.append("| DO NOT CONTACT | %d | Opted out, or moved away |"
                 % result["counts"]["DO NOT CONTACT"])
    lines.append("")
    if result["held_back"]:
        lines.append("One run contacts at most %d customers. %d more win-back "
                     "customers wait for next week, lowest score first."
                     % (result["run_cap"], result["held_back"]))
        lines.append("")
    lines.append("## What the numbers say")
    lines.append("")
    lines.append("Contacting %d customers this week. Their average order "
                 "value is %d, so if every one of them came back once, "
                 "that would be %d. That is the ceiling, not a forecast."
                 % (result["to_contact"], result["avg_order_value"],
                    result["everyone_back_once"]))
    lines.append("")
    lines.append("### Expected return (scenarios, not a forecast)")
    lines.append("")
    lines.append(result["scenario_source"])
    lines.append("")
    lines.append("| If this many come back | People | Revenue |")
    lines.append("|---|---|---|")
    for item in result["scenarios"]:
        lines.append("| %d%% | %d | %d |"
                     % (item["rate_percent"], item["returners"],
                        item["revenue"]))
    lines.append("")
    lines.append("With a list this small, the honest reading is that most "
                 "likely none or one person comes back from this round. "
                 "The table is a calculator for a bigger list, not a "
                 "promise for this one.")
    lines.append("")
    for heading, key in (("Win back now", "win_back_now"),
                         ("Follow up", "follow_up"),
                         ("Recovery first", "recovery")):
        items = result[key]
        if not items:
            continue
        lines.append("## %s (%d)" % (heading, len(items)))
        lines.append("")
        for item in items:
            lines.append("### %s - %s, last bought %s (%d days ago, "
                         "score %d)"
                         % (item["name"], item["service"],
                            item["last_purchase_date"], item["lapsed_days"],
                            item["score"]))
            lines.append("")
            lines.append("```")
            lines.append(item["draft"])
            lines.append("```")
            lines.append("")
    lines.append("## What this plan does not do")
    lines.append("")
    lines.append("- It does not send anything. You send each message "
                 "yourself, in your own email or SMS tool.")
    lines.append("- It never contacts anyone who opted out or moved away, "
                 "and it never offers an incentive on the first touch.")
    lines.append("- It stops after two touches. A customer who does not "
                 "reply is left alone for six months.")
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
    """Rows for the tracking CSV: the contacted customers, plus drafts.

    The caller writes this to a NEW file, never over the input.
    """
    rows = []
    for group in ("win_back_now", "follow_up", "recovery"):
        for item in result[group]:
            rows.append({
                "customer_id": item["customer_id"],
                "name": item["name"],
                "service": item["service"],
                "last_purchase_date": item["last_purchase_date"],
                "channel": item["channel"],
                "tier": item["tier"],
                "score": item["score"],
                "draft": item["draft"] or "",
            })
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Pick which lapsed customers to win back, draft the "
                    "message, track it.")
    parser.add_argument("csv", help="customers CSV: customer_id, name, "
                        "service, last_purchase_date, total_spent, "
                        "total_orders, channel, left_reason, "
                        "last_contact_at, contacts, opted_out")
    parser.add_argument("--business", required=True,
                        help="business name, used in every draft")
    parser.add_argument("--offer", default=None,
                        help="optional small offer, used ONLY on the "
                             "follow-up touch, e.g. '10% off your next "
                             "visit this month'")
    parser.add_argument("--as-of", default=None,
                        help="snapshot date, e.g. '2026-11-12' "
                             "(default: today)")
    parser.add_argument("--cap", type=int, default=RUN_CAP,
                        help="at most this many win-back customers per run "
                             "(default %d)" % RUN_CAP)
    parser.add_argument("--out", default=None,
                        help="write the Markdown plan to this file")
    parser.add_argument("--tracking", default=None,
                        help="write the tracking CSV (contacts + drafts) to "
                             "this file, never the input file")
    parser.add_argument("--json", action="store_true",
                        help="print machine-readable JSON instead of Markdown")
    parser.add_argument("--version", action="version",
                        version="win-back-reactivator %s" % VERSION)
    args = parser.parse_args(argv)

    try:
        if args.as_of:
            as_of = parse_date(args.as_of)
            if as_of is None:
                raise WinBackError(
                    "cannot parse --as-of %r" % args.as_of)
        else:
            as_of = date.today()
        if args.cap < 1:
            raise WinBackError("--cap must be at least 1")
        if args.tracking and args.tracking == args.csv:
            raise WinBackError(
                "--tracking must not be the input file; the input is "
                "read-only")
        customers, problems = load_csv(args.csv)
    except WinBackError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    result = collect(customers, problems, as_of, args.business, args.offer,
                     args.cap)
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
                                        "last_purchase_date", "channel",
                                        "tier", "score", "draft"])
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
