#!/usr/bin/env python3
"""no-show-reducer: audit appointment no-shows from a booking CSV.

Reads a booking export (past appointments plus upcoming ones) and reports:
the business's own no-show rate and its cost, the rate broken down by
service, day of week, lead time and reminder status, a risk flag on each
upcoming booking, the confirm/remind/reschedule messages to send, and one
policy recommendation that fits the numbers.

Standard library only. No network. The input file is never written to.
"""

import argparse
import csv
import json
import sys
from datetime import date, datetime

VERSION = "0.1.0"

# Verdict bands: the skill's own, from SkillMedev's red lines (<5% healthy,
# >10% systemic) and the clinic average of about 23% (Dantas 2018).
HEALTHY_MAX = 5.0
LEAKING_MIN = 15.0
# A segment needs this many decided appointments before it is shown, so a
# single booking cannot look like a pattern.
SEGMENT_MIN = 3
# Risk score bands for upcoming bookings.
RISK_HIGH_MIN = 4
RISK_MEDIUM_MIN = 2
# Reminders cut non-attendance by about 34% (Hasvold & Wootton 2011, 29
# studies). Used only as a scenario input on the owner's own lost revenue.
REMINDER_EFFECT = 0.34
# No-show follow-ups are drafted only for no-shows this recent.
FOLLOW_UP_WINDOW_DAYS = 7
LEAD_LONG_DAYS = 7

DATE_FORMATS = (
    "%Y-%m-%d %H:%M",
    "%Y-%m-%dT%H:%M",
    "%Y-%m-%d",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y",
    "%d %b %Y %H:%M",
    "%d %b %Y",
)
DATE_ONLY_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d %b %Y")


def _parse_datetime(value):
    """Parse a date or datetime string; returns a datetime or None."""
    value = value.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def _parse_date(value):
    """Parse a date-only string; returns a date or None."""
    value = value.strip()
    for fmt in DATE_ONLY_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def _round_half_up(value):
    """Round to the nearest integer, halves up (not banker's rounding)."""
    return int(value + 0.5) if value >= 0 else -int(-value + 0.5)


def _read_bool(value):
    return value.strip().lower() in ("1", "true", "yes", "y")


def _read_int(value, default=0):
    try:
        return int(float(value.strip()))
    except (ValueError, AttributeError):
        return default


def _read_float(value):
    try:
        return float(value.strip())
    except (ValueError, AttributeError):
        return None


def _first_name(name):
    return name.strip().split()[0] if name.strip() else name


def _lead_days(row):
    """Days between booking and appointment; None if booked date missing."""
    if row["booked_at"] is None:
        return None
    return (row["appointment_at"].date() - row["booked_at"].date()).days


def _lead_bucket(lead):
    if lead is None:
        return None
    if lead <= 1:
        return "0-1 days"
    if lead <= 7:
        return "2-7 days"
    return "8+ days"


def load_bookings(path):
    """Load the CSV. Returns (rows, problems)."""
    rows = []
    problems = []
    seen_ids = set()
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fields = {name.strip().lower(): name for name in (reader.fieldnames or [])}

        def get(row, key):
            name = fields.get(key)
            if name is None:
                return ""
            value = row.get(name)
            return value if value is not None else ""

        for line_no, raw in enumerate(reader, start=2):
            appointment_id = get(raw, "appointment_id").strip()
            name = get(raw, "customer_name").strip()
            service = get(raw, "service").strip()
            appt_raw = get(raw, "appointment_datetime").strip()
            status = get(raw, "status").strip().lower()

            if not appointment_id or not name or not service or not appt_raw:
                problems.append(
                    "line %d: missing appointment_id, customer_name, "
                    "service or appointment_datetime" % line_no
                )
                continue
            if appointment_id in seen_ids:
                problems.append(
                    "line %d: duplicate appointment_id %s" % (line_no, appointment_id)
                )
                continue
            seen_ids.add(appointment_id)

            appointment_at = _parse_datetime(appt_raw)
            if appointment_at is None:
                problems.append(
                    "line %d: unparseable appointment_datetime %r"
                    % (line_no, appt_raw)
                )
                continue
            if status not in ("attended", "no-show", "cancelled", "booked"):
                problems.append(
                    "line %d: unknown status %r" % (line_no, status)
                )
                continue

            booked_raw = get(raw, "booked_datetime").strip()
            booked_at = _parse_datetime(booked_raw) if booked_raw else None
            if booked_raw and booked_at is None:
                problems.append(
                    "line %d: unparseable booked_datetime %r" % (line_no, booked_raw)
                )
                continue
            if booked_at is not None and booked_at > appointment_at:
                problems.append(
                    "line %d: booked_datetime is after appointment_datetime"
                    % line_no
                )
                continue

            rows.append({
                "appointment_id": appointment_id,
                "customer_name": name,
                "service": service,
                "appointment_at": appointment_at,
                "booked_at": booked_at,
                "status": status,
                "fee": _read_float(get(raw, "fee")),
                "reminders": _read_int(get(raw, "reminders"), 0),
                "confirmed": _read_bool(get(raw, "confirmed")),
                "prior_no_shows": _read_int(get(raw, "prior_no_shows"), 0),
                "first_visit": _read_bool(get(raw, "first_visit")),
            })
    return rows, problems


def _segment_rate(rows):
    """No-show rate for a list of decided rows; None if empty."""
    decided = [r for r in rows if r["status"] in ("attended", "no-show")]
    if not decided:
        return None
    no_shows = sum(1 for r in decided if r["status"] == "no-show")
    return {
        "decided": len(decided),
        "no_shows": no_shows,
        "rate": round(no_shows / len(decided) * 100, 1),
    }


def _segments(rows, key_fn, order=None):
    """Rate per segment, keeping only segments with SEGMENT_MIN decided."""
    groups = {}
    for row in rows:
        key = key_fn(row)
        if key is None:
            continue
        groups.setdefault(key, []).append(row)
    result = {}
    for key, members in groups.items():
        stat = _segment_rate(members)
        if stat is not None and stat["decided"] >= SEGMENT_MIN:
            result[key] = stat
    if order:
        return {key: result[key] for key in order if key in result}
    return dict(sorted(result.items()))


def _weekday_name(row):
    return row["appointment_at"].strftime("%A")


def _risk_score(row):
    """Risk points for an upcoming booking (see review-notes.md)."""
    score = 0
    reasons = []
    if not row["confirmed"]:
        score += 2
        reasons.append("not confirmed")
    if row["prior_no_shows"] >= 2:
        score += 2
        reasons.append("%d prior no-shows" % row["prior_no_shows"])
    elif row["prior_no_shows"] == 1:
        score += 1
        reasons.append("1 prior no-show")
    lead = _lead_days(row)
    if lead is not None and lead > LEAD_LONG_DAYS:
        score += 1
        reasons.append("booked %d days ahead" % lead)
    if row["first_visit"]:
        score += 1
        reasons.append("first visit")
    if row["reminders"] == 0:
        score += 1
        reasons.append("no reminder sent yet")
    if score >= RISK_HIGH_MIN:
        band = "HIGH"
    elif score >= RISK_MEDIUM_MIN:
        band = "MEDIUM"
    else:
        band = "LOW"
    return score, band, reasons


def _fmt_datetime(moment):
    return moment.strftime("%d %B %Y at %H:%M")


def _fmt_date(moment):
    return moment.strftime("%d %B %Y")


def draft_confirm(row, business):
    return (
        "Hi %s, you are booked with %s on %s for %s. "
        "Reply C to confirm or R to reschedule. "
        "Questions? Just reply to this message."
        % (
            _first_name(row["customer_name"]),
            business,
            _fmt_datetime(row["appointment_at"]),
            row["service"],
        )
    )


def draft_remind(row, business):
    return (
        "Hi %s, reminder: %s tomorrow, %s, for %s. "
        "Reply C to confirm or R to reschedule."
        % (
            _first_name(row["customer_name"]),
            business,
            row["appointment_at"].strftime("%H:%M"),
            row["service"],
        )
    )


def draft_morning(row, business):
    return (
        "Hi %s, good morning. %s today at %s for %s. "
        "Running late? Reply here and we will adjust."
        % (
            _first_name(row["customer_name"]),
            business,
            row["appointment_at"].strftime("%H:%M"),
            row["service"],
        )
    )


def draft_follow_up(row, business):
    return (
        "Hi %s, we missed you at %s on %s for %s. No worries at all. "
        "Would you like a new slot this week? Reply here and we will "
        "find one that suits you."
        % (
            _first_name(row["customer_name"]),
            business,
            _fmt_date(row["appointment_at"]),
            row["service"],
        )
    )


def analyze(rows, business, as_of):
    """Compute the full audit. Returns a plain-data dict."""
    past = [r for r in rows if r["status"] in ("attended", "no-show")]
    decided = past
    no_shows = [r for r in past if r["status"] == "no-show"]
    cancelled = [r for r in rows if r["status"] == "cancelled"]
    upcoming = [r for r in rows if r["status"] == "booked"]
    stale = [r for r in upcoming if r["appointment_at"].date() < as_of]
    upcoming = [r for r in upcoming if r["appointment_at"].date() >= as_of]

    rate = 0.0
    if decided:
        rate = round(len(no_shows) / len(decided) * 100, 1)
    if rate <= HEALTHY_MAX:
        verdict = "HEALTHY"
    elif rate <= LEAKING_MIN:
        verdict = "NEEDS WORK"
    else:
        verdict = "LEAKING"

    lost = sum(r["fee"] for r in no_shows if r["fee"] is not None)
    no_fee = sum(1 for r in no_shows if r["fee"] is None)
    recoverable = _round_half_up(lost * REMINDER_EFFECT) if lost else 0
    avg_fee = _round_half_up(lost / len(no_shows)) if no_shows and lost else 0

    reminded = [r for r in decided if r["reminders"] >= 1]
    unreminded = [r for r in decided if r["reminders"] == 0]
    reminded_stat = _segment_rate(reminded)
    unreminded_stat = _segment_rate(unreminded)

    segments = {
        "by_service": _segments(decided, lambda r: r["service"]),
        "by_weekday": _segments(
            decided,
            _weekday_name,
            order=["Monday", "Tuesday", "Wednesday", "Thursday",
                   "Friday", "Saturday", "Sunday"],
        ),
        "by_lead_time": _segments(
            decided,
            lambda r: _lead_bucket(_lead_days(r)),
            order=["0-1 days", "2-7 days", "8+ days"],
        ),
        "by_reminder": _segments(
            decided,
            lambda r: "reminded (1+)" if r["reminders"] >= 1 else "no reminder",
            order=["reminded (1+)", "no reminder"],
        ),
    }

    risk_list = []
    for row in sorted(upcoming, key=lambda r: (-_risk_score(r)[0], r["appointment_at"])):
        score, band, reasons = _risk_score(row)
        risk_list.append({
            "appointment_id": row["appointment_id"],
            "customer_name": row["customer_name"],
            "service": row["service"],
            "appointment_datetime": row["appointment_at"].strftime("%Y-%m-%d %H:%M"),
            "fee": row["fee"],
            "risk_score": score,
            "risk_band": band,
            "reasons": reasons,
            "confirm_draft": draft_confirm(row, business),
            "remind_draft": draft_remind(row, business),
            "morning_draft": draft_morning(row, business),
        })

    recent_no_shows = [
        r for r in no_shows
        if 0 <= (as_of - r["appointment_at"].date()).days <= FOLLOW_UP_WINDOW_DAYS
    ]
    follow_ups = [{
        "appointment_id": r["appointment_id"],
        "customer_name": r["customer_name"],
        "service": r["service"],
        "appointment_datetime": r["appointment_at"].strftime("%Y-%m-%d %H:%M"),
        "draft": draft_follow_up(r, business),
    } for r in sorted(recent_no_shows, key=lambda r: r["appointment_at"])]

    offenders = {}
    for row in no_shows:
        key = row["customer_name"].strip().lower()
        entry = offenders.setdefault(key, {
            "customer_name": row["customer_name"],
            "no_shows": 0,
            "lost": 0.0,
        })
        entry["no_shows"] += 1
        if row["fee"] is not None:
            entry["lost"] += row["fee"]
    repeat_offenders = []
    for entry in offenders.values():
        if entry["no_shows"] >= 2:
            entry["lost"] = _round_half_up(entry["lost"])
            entry["escalation"] = (
                "confirmation-required + deposit"
                if entry["no_shows"] >= 3
                else "confirmation-required"
            )
            repeat_offenders.append(entry)
    repeat_offenders.sort(key=lambda e: (-e["no_shows"], -e["lost"]))

    week_groups = {}
    for row in decided:
        monday = row["appointment_at"].date()
        monday = monday.fromordinal(monday.toordinal() - monday.weekday())
        week_groups.setdefault(monday, []).append(row)
    weekly_trend = []
    for monday in sorted(week_groups):
        stat = _segment_rate(week_groups[monday])
        if stat is not None and stat["decided"] >= SEGMENT_MIN:
            weekly_trend.append({
                "week_of": monday.isoformat(),
                "decided": stat["decided"],
                "no_shows": stat["no_shows"],
                "rate": stat["rate"],
            })

    policy = _recommend_policy(
        rate, reminded_stat, unreminded_stat, no_shows, decided
    )

    return {
        "business": business,
        "as_of": as_of.isoformat(),
        "total_rows": len(rows),
        "decided": len(decided),
        "attended": len(decided) - len(no_shows),
        "no_shows": len(no_shows),
        "cancelled": len(cancelled),
        "upcoming": len(upcoming),
        "stale_bookings": len(stale),
        "no_show_rate": rate,
        "verdict": verdict,
        "lost_revenue": _round_half_up(lost),
        "avg_no_show_fee": avg_fee,
        "no_shows_without_fee": no_fee,
        "recoverable_scenario": recoverable,
        "segments": segments,
        "reminded": reminded_stat,
        "unreminded": unreminded_stat,
        "risk_list": risk_list,
        "follow_ups": follow_ups,
        "repeat_offenders": repeat_offenders,
        "weekly_trend": weekly_trend,
        "policy": policy,
    }


def _recommend_policy(rate, reminded_stat, unreminded_stat, no_shows, decided):
    """One policy from the numbers, in the order set in review-notes.md."""
    if (
        reminded_stat is not None
        and unreminded_stat is not None
        and reminded_stat["decided"] >= 5
        and unreminded_stat["decided"] >= 5
        and unreminded_stat["rate"] > 0
        and reminded_stat["rate"] <= unreminded_stat["rate"] / 2
    ):
        return {
            "key": "reminder-timing",
            "title": "Install the reminder ladder",
            "evidence": (
                "Appointments with a reminder no-show at %.1f%%, against "
                "%.1f%% with no reminder. The gap is worth more than any "
                "deposit rule right now."
                % (reminded_stat["rate"], unreminded_stat["rate"])
            ),
            "action": (
                "Send a confirmation at booking, a reminder 24 hours "
                "before, and a morning-of message. Ask for a reply to "
                "confirm on each one."
            ),
        }
    if no_shows:
        repeat = sum(1 for r in no_shows if r["prior_no_shows"] >= 2)
        if repeat / len(no_shows) >= 0.3:
            return {
                "key": "repeat-offenders",
                "title": "Deposit and confirmation for repeat no-shows",
                "evidence": (
                    "%d of %d no-shows (%.0f%%) came from customers with "
                    "2 or more prior no-shows."
                    % (repeat, len(no_shows), repeat / len(no_shows) * 100)
                ),
                "action": (
                    "Any customer with 2 prior no-shows gets "
                    "confirmation-required bookings and a deposit on "
                    "high-value slots. Everyone else stays on the normal "
                    "ladder."
                ),
            }
        long_lead = sum(
            1 for r in no_shows
            if _lead_days(r) is not None and _lead_days(r) > LEAD_LONG_DAYS
        )
        if long_lead / len(no_shows) > 0.5:
            return {
                "key": "long-lead",
                "title": "Shorten the booking window for long-lead bookings",
                "evidence": (
                    "%d of %d no-shows (%.0f%%) were booked more than 7 "
                    "days ahead."
                    % (long_lead, len(no_shows), long_lead / len(no_shows) * 100)
                ),
                "action": (
                    "Cap the booking window, or call to confirm any "
                    "booking made more than 7 days ahead, 2 days before "
                    "the visit. If it is not confirmed, release the slot "
                    "to the waitlist."
                ),
            }
    if rate > LEAKING_MIN:
        return {
            "key": "deposit",
            "title": "Take a deposit on high-value appointments",
            "evidence": (
                "The no-show rate is %.1f%%. No single pattern explains "
                "it, so the fix is a deposit that makes the slot worth "
                "keeping."
                % rate
            ),
            "action": (
                "Take a deposit on appointments reserving a long slot or "
                "requiring ordered materials, 10-20 percent of the quote "
                "or a flat amount, credited to the bill. Do not take one "
                "on short diagnostic visits."
            ),
        }
    return {
        "key": "keep-ladder",
        "title": "Keep the ladder, re-measure monthly",
        "evidence": (
            "The no-show rate is %.1f%%. No segment stands out and no "
            "single fix is indicated."
            % rate
        ),
        "action": (
            "Keep the confirmation at booking, the 24-hour reminder and "
            "the morning-of message. Re-run this audit monthly and watch "
            "the rate, not the feeling."
        ),
    }


def _segment_table(title, segments):
    lines = ["## %s" % title, "", "| Segment | Decided | No-shows | Rate |",
             "|---|---|---|---|"]
    for name, stat in segments.items():
        lines.append("| %s | %d | %d | %.1f%% |"
                     % (name, stat["decided"], stat["no_shows"], stat["rate"]))
    lines.append("")
    return lines


def render_report(result):
    """Render the Markdown plan."""
    lines = []
    lines.append("# No-show audit")
    lines.append("")
    lines.append("Business: %s - snapshot %s, %d appointments in the file."
                 % (result["business"], result["as_of"], result["total_rows"]))
    lines.append("")
    lines.append("## Verdict: %s" % result["verdict"])
    lines.append("")
    lines.append(
        "No-show rate %.1f%% (%d of %d decided appointments). "
        "%d attended, %d cancelled, %d upcoming."
        % (
            result["no_show_rate"],
            result["no_shows"],
            result["decided"],
            result["attended"],
            result["cancelled"],
            result["upcoming"],
        )
    )
    if result["stale_bookings"]:
        lines.append("")
        lines.append(
            "%d upcoming booking(s) have an appointment date before the "
            "snapshot date and were never resolved. They are not in the "
            "rate and not in the risk list."
            % result["stale_bookings"]
        )
    lines.append("")
    lines.append("## What the numbers say")
    lines.append("")
    lines.append(
        "Lost revenue from no-shows: %d (average %d per no-show). "
        "If reminders cut non-attendance by 34%% (Hasvold and Wootton "
        "2011, 29 studies), the recoverable part of that loss is about "
        "%d. That is a scenario, not a forecast."
        % (
            result["lost_revenue"],
            result["avg_no_show_fee"],
            result["recoverable_scenario"],
        )
    )
    if result["no_shows_without_fee"]:
        lines.append("")
        lines.append(
            "%d no-show appointment(s) had no fee recorded, so they count "
            "in the rate but not in the money."
            % result["no_shows_without_fee"]
        )
    lines.append("")
    if result["reminded"] and result["unreminded"]:
        lines.append(
            "With a reminder: %.1f%% no-show (%d decided). Without one: "
            "%.1f%% (%d decided)."
            % (
                result["reminded"]["rate"],
                result["reminded"]["decided"],
                result["unreminded"]["rate"],
                result["unreminded"]["decided"],
            )
        )
        lines.append("")
    lines.extend(_segment_table("By service", result["segments"]["by_service"]))
    lines.extend(_segment_table("By day of week", result["segments"]["by_weekday"]))
    lines.extend(_segment_table("By lead time", result["segments"]["by_lead_time"]))
    lines.extend(
        _segment_table("By reminder", result["segments"]["by_reminder"])
    )
    if result["weekly_trend"]:
        lines.append("## Trend by week")
        lines.append("")
        lines.append("| Week of | Decided | No-shows | Rate |")
        lines.append("|---|---|---|---|")
        for week in result["weekly_trend"]:
            lines.append("| %s | %d | %d | %.1f%% |"
                         % (week["week_of"], week["decided"],
                            week["no_shows"], week["rate"]))
        lines.append("")
    lines.append("## Repeat no-shows")
    lines.append("")
    if not result["repeat_offenders"]:
        lines.append("No customer no-showed twice or more in this file.")
        lines.append("")
    for entry in result["repeat_offenders"]:
        lines.append(
            "- %s: %d no-shows, %d lost. Put them on %s."
            % (entry["customer_name"], entry["no_shows"], entry["lost"],
               entry["escalation"])
        )
    lines.append("")
    lines.append("## Upcoming bookings at risk")
    lines.append("")
    if not result["risk_list"]:
        lines.append("No upcoming bookings in the file.")
        lines.append("")
    for item in result["risk_list"]:
        lines.append(
            "### %s - %s, %s (%s risk, score %d)"
            % (
                item["customer_name"],
                item["service"],
                item["appointment_datetime"],
                item["risk_band"],
                item["risk_score"],
            )
        )
        lines.append("")
        lines.append("Why: %s." % "; ".join(item["reasons"]) if item["reasons"]
                     else "Why: nothing stands out.")
        lines.append("")
        lines.append("Confirm now:")
        lines.append("")
        lines.append("```")
        lines.append(item["confirm_draft"])
        lines.append("```")
        lines.append("")
        lines.append("Remind 24 hours before:")
        lines.append("")
        lines.append("```")
        lines.append(item["remind_draft"])
        lines.append("```")
        lines.append("")
    if result["follow_ups"]:
        lines.append("## No-show follow-ups (last 7 days)")
        lines.append("")
        for item in result["follow_ups"]:
            lines.append(
                "### %s - %s, %s"
                % (item["customer_name"], item["service"],
                   item["appointment_datetime"])
            )
            lines.append("")
            lines.append("```")
            lines.append(item["draft"])
            lines.append("```")
            lines.append("")
    lines.append("## The one fix to make")
    lines.append("")
    policy = result["policy"]
    lines.append("**%s.** %s" % (policy["title"], policy["evidence"]))
    lines.append("")
    lines.append(policy["action"])
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Audit appointment no-shows from a booking CSV."
    )
    parser.add_argument("csv", help="booking CSV file")
    parser.add_argument("--business", required=True,
                        help="business name, used in every draft")
    parser.add_argument("--as-of", default=None,
                        help="snapshot date YYYY-MM-DD (default: today)")
    parser.add_argument("--out", default=None,
                        help="save the Markdown plan to this file")
    parser.add_argument("--json", action="store_true",
                        help="print machine-readable output")
    parser.add_argument("--version", action="version",
                        version="no-show-reducer %s" % VERSION)
    args = parser.parse_args(argv)

    as_of = _parse_date(args.as_of) if args.as_of else date.today()
    if as_of is None:
        parser.error("--as-of must be YYYY-MM-DD")

    try:
        rows, problems = load_bookings(args.csv)
    except FileNotFoundError:
        print("error: file not found: %s" % args.csv, file=sys.stderr)
        return 2
    except OSError as exc:
        print("error: cannot read %s: %s" % (args.csv, exc), file=sys.stderr)
        return 2

    result = analyze(rows, args.business, as_of)
    result["problems"] = problems

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        report = render_report(result)
        if problems:
            report += "\n## Problems skipped\n\n"
            for problem in problems:
                report += "- %s\n" % problem
        if args.out:
            with open(args.out, "w", encoding="utf-8") as handle:
                handle.write(report)
            print("plan written to %s" % args.out)
        else:
            print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
