#!/usr/bin/env python3
"""lead-response-audit: audit speed-to-lead from a CSV export.

Turn a CRM / form / call-log CSV into a plain-English SLA report: how fast
first replies actually happen, which leads never get answered, where the wait
comes from, and what to fix.

Standard library only. No network. Reads one CSV, writes nothing unless
--out is given.

Input columns (header names are case-insensitive):
  required : lead_id, created_at
  optional : source, owner, first_response_at, won, touches
  - created_at / first_response_at accept ISO 8601 (with T or a space,
    optional Z or +HH:MM offset), "DD/MM/YYYY HH:MM" (day-first) and
    "DD Mon YYYY HH:MM". Naive timestamps are treated as already in business
    local time; aware timestamps are converted to --tz.
  - first_response_at empty means nobody replied (yet).
  - won is 1/0, true/false, yes/no. touches is the number of outbound
    attempts (including the first reply); 0 means no attempt at all.
  - A file mixing naive and aware timestamps is rejected with a clear error
    instead of guessing.

Business-hours math: --open/--close (HH:MM) and --days (mon-fri, mon-sat,
everyday, or a comma list) define the working week. Response time is reported
both as clock minutes and as business minutes (waiting time that fell inside
business hours). The split is the finding that decides the fix: waiting while
staff were on is a routing problem; waiting because nobody was at work is a
coverage problem.
"""

import argparse
import csv
import json
import sys
from datetime import datetime, timedelta, time, timezone

VERSION = "0.1.0"

# Timestamp formats tried after ISO 8601.
_STRPTIME_FORMATS = (
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y %H:%M:%S",
    "%Y/%m/%d %H:%M",
    "%Y/%m/%d %H:%M:%S",
    "%d %b %Y %H:%M",
    "%d %B %Y %H:%M",
)

_WEEKDAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}

DEFAULT_GOAL_MINUTES = 5      # aim: first reply within 5 minutes
DEFAULT_SLA_MINUTES = 60      # hard limit: first reply within 1 hour (HBR 2011)
DEFAULT_OPEN = time(9, 0)
DEFAULT_CLOSE = time(17, 0)
DEFAULT_DAYS = frozenset((0, 1, 2, 3, 4))  # Mon-Fri


class AuditError(Exception):
    """A problem with the input that stops the audit."""


def parse_days(spec):
    """Parse a --days spec into a frozenset of weekday numbers (Mon=0)."""
    spec = spec.strip().lower()
    if spec in ("everyday", "all"):
        return frozenset(range(7))
    if "-" in spec and "," not in spec:
        start, end = [p.strip() for p in spec.split("-", 1)]
        if start not in _WEEKDAYS or end not in _WEEKDAYS:
            raise AuditError("--days range must use mon..sun, e.g. mon-fri")
        lo, hi = _WEEKDAYS[start], _WEEKDAYS[end]
        if hi < lo:
            raise AuditError("--days range must not wrap past Sunday")
        return frozenset(range(lo, hi + 1))
    days = set()
    for part in spec.split(","):
        part = part.strip()
        if part not in _WEEKDAYS:
            raise AuditError("--days must use mon..sun, e.g. mon-fri")
        days.add(_WEEKDAYS[part])
    if not days:
        raise AuditError("--days must name at least one day")
    return frozenset(days)


def parse_hhmm(spec):
    """Parse an HH:MM spec into a datetime.time."""
    try:
        hour, minute = spec.strip().split(":")
        return time(int(hour), int(minute))
    except (ValueError, AttributeError):
        raise AuditError('--open/--close must be HH:MM, e.g. 09:00')


def parse_tz(spec):
    """Parse a --tz spec into a timezone. Accepts UTC or +HH:MM / -HH:MM."""
    spec = spec.strip()
    if spec.upper() == "UTC":
        return timezone.utc
    sign = 1
    if spec.startswith("+"):
        spec = spec[1:]
    elif spec.startswith("-"):
        sign = -1
        spec = spec[1:]
    else:
        raise AuditError('--tz must be UTC or +HH:MM / -HH:MM, e.g. +06:00')
    try:
        hour, minute = spec.split(":")
        return timezone(sign * timedelta(hours=int(hour), minutes=int(minute)))
    except ValueError:
        raise AuditError('--tz must be UTC or +HH:MM / -HH:MM, e.g. +06:00')


def parse_timestamp(raw):
    """Parse one timestamp string.

    Returns (datetime, was_aware). Naive datetimes are returned as-is;
    aware ones are returned as-is too, conversion happens in load_csv so a
    mixed file can be detected first. Returns (None, False) for blank input.
    Raises ValueError for an unparseable non-blank value.
    """
    raw = (raw or "").strip()
    if not raw:
        return None, False
    candidate = raw[:-1] + "+00:00" if raw.endswith(("Z", "z")) else raw
    try:
        parsed = datetime.fromisoformat(candidate)
        return parsed, parsed.tzinfo is not None
    except ValueError:
        pass
    for fmt in _STRPTIME_FORMATS:
        try:
            return datetime.strptime(raw, fmt), False
        except ValueError:
            continue
    raise ValueError("unrecognised timestamp: %r" % raw)


def business_minutes(start, end, open_at, close_at, weekdays):
    """Minutes between start and end that fell inside business hours.

    Walks day by day, so weekends and out-of-hours stretches are handled
    exactly. Returns 0.0 when end <= start. start/end must be in the same
    (business-local) frame.
    """
    if end <= start:
        return 0.0
    total = 0.0
    day = start.date()
    last = end.date()
    while day <= last:
        if day.weekday() in weekdays:
            open_dt = datetime.combine(day, open_at)
            close_dt = datetime.combine(day, close_at)
            if start.tzinfo is not None:
                open_dt = open_dt.replace(tzinfo=start.tzinfo)
                close_dt = close_dt.replace(tzinfo=start.tzinfo)
            low = max(start, open_dt)
            high = min(end, close_dt)
            if high > low:
                total += (high - low).total_seconds() / 60.0
        day += timedelta(days=1)
    return total


def _in_business_hours(moment, open_at, close_at, weekdays):
    if moment.weekday() not in weekdays:
        return False
    return open_at <= moment.time() < close_at


def _parse_won(raw):
    raw = (raw or "").strip().lower()
    if raw in ("", "na", "n/a", "unknown"):
        return None
    if raw in ("1", "true", "yes", "y", "won"):
        return True
    if raw in ("0", "false", "no", "n", "lost"):
        return False
    raise ValueError("unrecognised won value: %r" % raw)


def _parse_touches(raw):
    raw = (raw or "").strip()
    if raw == "":
        return 0
    value = int(raw)
    if value < 0:
        raise ValueError("touches cannot be negative: %r" % raw)
    return value


def load_csv(path, business_tz):
    """Load and validate the leads CSV.

    Returns (leads, problems) where leads is a list of dicts and problems is
    a list of human-readable lines for rows that could not be used.
    """
    try:
        handle = open(path, newline="", encoding="utf-8-sig")
    except OSError as exc:
        raise AuditError("cannot read %s: %s" % (path, exc))
    with handle:
        try:
            rows = list(csv.DictReader(handle))
        except csv.Error as exc:
            raise AuditError("cannot parse %s as CSV: %s" % (path, exc))
    if not rows:
        raise AuditError("no data rows in %s" % path)

    headers = {}
    for key in (rows[0].keys() if rows else []):
        if key is None:
            continue
        headers[key.strip().lower()] = key
    missing = [c for c in ("lead_id", "created_at") if c not in headers]
    if missing:
        raise AuditError(
            "missing required column(s): %s (found: %s)"
            % (", ".join(missing), ", ".join(sorted(headers)))
        )

    def cell(row, name):
        key = headers.get(name)
        if key is None:
            return ""
        value = row.get(key)
        return "" if value is None else str(value)

    leads, problems = [], []
    seen_ids = set()
    saw_aware, saw_naive = False, False
    for index, row in enumerate(rows, start=2):  # line 1 is the header
        lead_id = cell(row, "lead_id").strip()
        if not lead_id:
            problems.append("line %d: skipped, empty lead_id" % index)
            continue
        if lead_id in seen_ids:
            problems.append(
                "line %d: skipped, duplicate lead_id %r (counted once)"
                % (index, lead_id)
            )
            continue
        seen_ids.add(lead_id)
        try:
            created, created_aware = parse_timestamp(cell(row, "created_at"))
            if created is None:
                raise ValueError("missing created_at")
            replied, replied_aware = parse_timestamp(cell(row, "first_response_at"))
            won = _parse_won(cell(row, "won"))
            touches = _parse_touches(cell(row, "touches"))
        except ValueError as exc:
            problems.append("line %d: skipped, %s" % (index, exc))
            continue
        if created_aware:
            saw_aware = True
        else:
            saw_naive = True
        if replied is not None and replied_aware:
            saw_aware = True
        elif replied is not None:
            saw_naive = True
        if replied is not None and replied < created:
            problems.append(
                "line %d: skipped, first_response_at is before created_at "
                "for lead %r" % (index, lead_id)
            )
            continue
        leads.append({
            "lead_id": lead_id,
            "source": cell(row, "source").strip() or "unknown",
            "owner": cell(row, "owner").strip() or "unassigned",
            "created": created,
            "created_aware": created_aware,
            "replied": replied,
            "replied_aware": replied_aware,
            "won": won,
            "touches": touches,
        })
    if saw_aware and saw_naive:
        raise AuditError(
            "mixed naive and aware timestamps in %s, export all timestamps "
            "in one form (either all with a timezone offset or all without)"
            % path
        )
    # Normalise every timestamp into the business timezone: aware timestamps
    # are converted, naive ones are already in business local time by
    # definition, so the business timezone is attached to them. After this
    # every datetime in a lead is aware, in the same frame.
    for lead in leads:
        if lead["created_aware"]:
            lead["created"] = lead["created"].astimezone(business_tz)
        else:
            lead["created"] = lead["created"].replace(tzinfo=business_tz)
        if lead["replied"] is not None and lead["replied_aware"]:
            lead["replied"] = lead["replied"].astimezone(business_tz)
        elif lead["replied"] is not None:
            lead["replied"] = lead["replied"].replace(tzinfo=business_tz)
    if not leads:
        raise AuditError("no usable rows in %s (%d problem(s))" % (path, len(problems)))
    return leads, problems


def _median(values):
    ordered = sorted(values)
    count = len(ordered)
    if count == 0:
        return None
    mid = count // 2
    if count % 2:
        return float(ordered[mid])
    return (ordered[mid - 1] + ordered[mid]) / 2.0


def _percentile(values, pct):
    ordered = sorted(values)
    if not ordered:
        return None
    rank = (len(ordered) - 1) * (pct / 100.0)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    frac = rank - low
    return ordered[low] * (1 - frac) + ordered[high] * frac


def _share(part, whole):
    return (part / whole * 100.0) if whole else 0.0


def audit(leads, problems, as_of, *, goal=DEFAULT_GOAL_MINUTES,
          sla=DEFAULT_SLA_MINUTES, open_at=DEFAULT_OPEN,
          close_at=DEFAULT_CLOSE, weekdays=DEFAULT_DAYS,
          job_value=None, close_rate=None):
    """Run the audit. Returns a dict of metrics (JSON-safe)."""
    answered = [lead for lead in leads if lead["replied"] is not None]
    never = [lead for lead in leads if lead["replied"] is None]

    for lead in answered:
        lead["clock_minutes"] = (
            lead["replied"] - lead["created"]).total_seconds() / 60.0
        lead["business_minutes"] = business_minutes(
            lead["created"], lead["replied"], open_at, close_at, weekdays)
        lead["arrived_in_hours"] = _in_business_hours(
            lead["created"], open_at, close_at, weekdays)
    for lead in never:
        lead["age_days"] = (as_of - lead["created"]).total_seconds() / 86400.0
        lead["arrived_in_hours"] = _in_business_hours(
            lead["created"], open_at, close_at, weekdays)

    clock = [lead["clock_minutes"] for lead in answered]
    business = [lead["business_minutes"] for lead in answered]

    def band_counts(minutes_list):
        return {
            "within_goal": sum(1 for m in minutes_list if m <= goal),
            "within_sla": sum(1 for m in minutes_list if m <= sla),
            "within_24h": sum(1 for m in minutes_list if m <= 1440),
        }

    clock_bands = band_counts(clock)
    business_bands = band_counts(business)

    in_hours = [lead for lead in answered if lead["arrived_in_hours"]]
    after_hours = [lead for lead in answered if not lead["arrived_in_hours"]]
    in_hours_never = [lead for lead in never if lead["arrived_in_hours"]]
    after_hours_never = [lead for lead in never if not lead["arrived_in_hours"]]

    def _by(field):
        table = {}
        for lead in leads:
            key = lead[field]
            entry = table.setdefault(key, {"n": 0, "answered": 0, "minutes": []})
            entry["n"] += 1
            if lead["replied"] is not None:
                entry["answered"] += 1
                entry["minutes"].append(lead["business_minutes"])
        out = []
        for key in sorted(table):
            entry = table[key]
            out.append({
                "name": key,
                "n": entry["n"],
                "answered": entry["answered"],
                "never": entry["n"] - entry["answered"],
                "median_business_minutes": _median(entry["minutes"]),
                "pct_within_sla": _share(
                    sum(1 for m in entry["minutes"] if m <= sla),
                    entry["answered"]),
            })
        return out

    by_source = _by("source")
    by_owner = _by("owner")
    has_owner = any(lead["owner"] != "unassigned" for lead in leads)

    touches_answered = [lead["touches"] for lead in answered]
    one_and_done = sum(1 for lead in answered if lead["touches"] <= 1)

    won_bands = None
    if any(lead["won"] is not None for lead in leads):
        bounds = (("under 5 min", 0, goal),
                  ("5 min - 1 hour", goal, sla),
                  ("1 - 24 hours", sla, 1440),
                  ("over 24 hours", 1440, None),
                  ("never answered", None, None))
        won_bands = []
        for label, low, high in bounds:
            if label == "never answered":
                members = [lead for lead in never if lead["won"] is not None]
            else:
                members = [
                    lead for lead in answered
                    if lead["won"] is not None
                    and (low is None or lead["clock_minutes"] > low)
                    and (high is None or lead["clock_minutes"] <= high)]
            won_count = sum(1 for lead in members if lead["won"])
            won_bands.append({
                "band": label,
                "n": len(members),
                "won": won_count,
                "win_rate_pct": _share(won_count, len(members)),
                "small_sample": len(members) < 10,
            })

    leak = None
    if job_value is not None and close_rate is not None:
        leak = {
            "never_answered": len(never),
            "job_value": job_value,
            "close_rate": close_rate,
            "at_stake": len(never) * close_rate * job_value,
        }

    never_share = len(never) / len(leads) if leads else 0.0
    median_business = _median(business)
    p90_business = _percentile(business, 90)
    if never_share >= 0.20 or (median_business is not None and median_business > sla):
        verdict = "LEAKING"
    elif (never_share >= 0.10
          or (median_business is not None and median_business > 15)
          or (p90_business is not None and p90_business > 240)):
        verdict = "NEEDS WORK"
    else:
        verdict = "HEALTHY"

    fixes = []
    if len(after_hours_never) + len(after_hours) > 0:
        after_share = _share(len(after_hours) + len(after_hours_never), len(leads))
        if after_share >= 25:
            fixes.append(
                "Cover after hours: %.0f%% of leads arrive outside business "
                "hours. Add an after-hours acknowledgement + AI reception so "
                "those leads get a reply the same evening, not the next "
                "morning." % after_share)
    if never_share >= 0.10:
        fixes.append(
            "Stop losing leads to silence: %d of %d leads (%0.0f%%) never got "
            "a first reply. Add instant acknowledgement on every channel and "
            "one named owner per lead, with automatic reassignment when "
            "nobody acts within %d minutes."
            % (len(never), len(leads), never_share * 100, sla))
    if median_business is not None and median_business > 15:
        fixes.append(
            "Speed up in-hours handling: the median reply takes %.0f business "
            "minutes. Give the owner a live queue sorted oldest-first and a "
            "15-minute nudge when a lead waits unclaimed."
            % median_business)
    if answered and one_and_done / len(answered) >= 0.5:
        fixes.append(
            "Follow up, don't just reply once: %.0f%% of answered leads got "
            "one touch and nothing after. Add a 3-touch follow-up sequence "
            "(day 1, day 3, day 7) that stops the moment a lead replies."
            % (one_and_done / len(answered) * 100))
    if not fixes:
        fixes.append(
            "Hold the standard: reply within %d minutes, keep one named owner "
            "per lead, and re-run this audit weekly, speed drifts back "
            "within weeks when nobody watches it." % goal)

    return {
        "version": VERSION,
        "as_of": as_of.isoformat(),
        "leads_total": len(leads),
        "answered": len(answered),
        "never_answered": len(never),
        "never_share_pct": never_share * 100.0,
        "row_problems": problems,
        "clock": {
            "median_minutes": _median(clock),
            "p90_minutes": _percentile(clock, 90),
            "min_minutes": min(clock) if clock else None,
            "max_minutes": max(clock) if clock else None,
            "pct_within_goal": _share(clock_bands["within_goal"], len(answered)),
            "pct_within_sla": _share(clock_bands["within_sla"], len(answered)),
            "pct_within_24h": _share(clock_bands["within_24h"], len(answered)),
        },
        "business": {
            "median_minutes": median_business,
            "p90_minutes": p90_business,
            "pct_within_goal": _share(business_bands["within_goal"], len(answered)),
            "pct_within_sla": _share(business_bands["within_sla"], len(answered)),
            "pct_within_24h": _share(business_bands["within_24h"], len(answered)),
        },
        "arrival": {
            "in_hours_leads": len(in_hours) + len(in_hours_never),
            "after_hours_leads": len(after_hours) + len(after_hours_never),
            "in_hours_median_clock": _median(
                [lead["clock_minutes"] for lead in in_hours]),
            "after_hours_median_clock": _median(
                [lead["clock_minutes"] for lead in after_hours]),
            "in_hours_never": len(in_hours_never),
            "after_hours_never": len(after_hours_never),
        },
        "never_list": [
            {"lead_id": lead["lead_id"], "source": lead["source"],
             "age_days": round(lead["age_days"], 1),
             "arrived_in_hours": lead["arrived_in_hours"]}
            for lead in sorted(never, key=lambda l: l["created"])
        ],
        "by_source": by_source,
        "by_owner": by_owner,
        "has_owner": has_owner,
        "touches": {
            "median": _median(touches_answered),
            "one_and_done": one_and_done,
            "one_and_done_pct": _share(one_and_done, len(answered)),
        },
        "won_by_band": won_bands,
        "leak_scenario": leak,
        "verdict": verdict,
        "fixes": fixes,
        "goal_minutes": goal,
        "sla_minutes": sla,
    }


def _fmt_minutes(value):
    if value is None:
        return "n/a"
    if value < 60:
        return "%.0f min" % value
    if value < 1440:
        return "%.1f h" % (value / 60.0)
    return "%.1f days" % (value / 1440.0)


def render_markdown(result):
    """Render the audit as a plain-English Markdown report."""
    lines = []
    lines.append("# Lead response audit")
    lines.append("")
    lines.append("Snapshot: %s, %d leads, %d answered, %d never answered."
                 % (result["as_of"][:16].replace("T", " "),
                    result["leads_total"], result["answered"],
                    result["never_answered"]))
    lines.append("")
    lines.append("## Verdict: %s" % result["verdict"])
    lines.append("")
    if result["verdict"] == "HEALTHY":
        lines.append("Replies are fast and almost no lead goes unanswered. "
                     "The job now is holding the standard.")
    elif result["verdict"] == "NEEDS WORK":
        lines.append("Replies are slower than they should be, or too many "
                     "leads go quiet. Fixable, see the fixes below.")
    else:
        lines.append("Leads are leaking. A large share never gets a reply, or "
                     "the typical reply takes over an hour of business time. "
                     "This is the first thing to fix.")
    lines.append("")
    lines.append("## Headline numbers")
    lines.append("")
    clock, business = result["clock"], result["business"]
    lines.append("| Measure | Clock time | Business-hours time |")
    lines.append("|---|---|---|")
    lines.append("| Median first reply | %s | %s |" % (
        _fmt_minutes(clock["median_minutes"]),
        _fmt_minutes(business["median_minutes"])))
    lines.append("| Slowest 10%% (p90) | %s | %s |" % (
        _fmt_minutes(clock["p90_minutes"]),
        _fmt_minutes(business["p90_minutes"])))
    lines.append("| Within %d min (goal) | %.0f%% | %.0f%% |" % (
        result["goal_minutes"], clock["pct_within_goal"],
        business["pct_within_goal"]))
    lines.append("| Within %d min (SLA) | %.0f%% | %.0f%% |" % (
        result["sla_minutes"], clock["pct_within_sla"],
        business["pct_within_sla"]))
    lines.append("| Within 24 hours | %.0f%% | %.0f%% |" % (
        clock["pct_within_24h"], business["pct_within_24h"]))
    lines.append("| Never answered | %d (%.0f%%) |, |" % (
        result["never_answered"], result["never_share_pct"]))
    lines.append("")
    arrival = result["arrival"]
    lines.append("## Where the wait comes from")
    lines.append("")
    lines.append("- %d leads arrived inside business hours, %d outside it."
                 % (arrival["in_hours_leads"], arrival["after_hours_leads"]))
    lines.append("- Median wait for in-hours arrivals: %s; for after-hours "
                 "arrivals: %s (clock time)."
                 % (_fmt_minutes(arrival["in_hours_median_clock"]),
                    _fmt_minutes(arrival["after_hours_median_clock"])))
    lines.append("- Never answered: %d arrived in hours, %d arrived after "
                 "hours." % (arrival["in_hours_never"],
                             arrival["after_hours_never"]))
    lines.append("  If most of the wait is after-hours arrivals, the fix is "
                 "coverage (evenings/weekends). If in-hours leads wait too, "
                 "the fix is routing (who owns it, and how fast).")
    lines.append("")
    if result["never_list"]:
        lines.append("## Never answered (%d)" % result["never_answered"])
        lines.append("")
        for item in result["never_list"]:
            lines.append("- %s (%s), waiting %.1f days, arrived %s" % (
                item["lead_id"], item["source"], item["age_days"],
                "in hours" if item["arrived_in_hours"] else "after hours"))
        lines.append("")
    lines.append("## By source")
    lines.append("")
    lines.append("| Source | Leads | Answered | Never | Median (business) | Within SLA |")
    lines.append("|---|---|---|---|---|---|")
    for row in result["by_source"]:
        lines.append("| %s | %d | %d | %d | %s | %.0f%% |" % (
            row["name"], row["n"], row["answered"], row["never"],
            _fmt_minutes(row["median_business_minutes"]),
            row["pct_within_sla"]))
    lines.append("")
    if result["has_owner"]:
        lines.append("## By owner")
        lines.append("")
        lines.append("| Owner | Leads | Answered | Never | Median (business) | Within SLA |")
        lines.append("|---|---|---|---|---|---|")
        for row in result["by_owner"]:
            lines.append("| %s | %d | %d | %d | %s | %.0f%% |" % (
                row["name"], row["n"], row["answered"], row["never"],
                _fmt_minutes(row["median_business_minutes"]),
                row["pct_within_sla"]))
        lines.append("")
    lines.append("## Follow-up cadence")
    lines.append("")
    lines.append("- Median touches per answered lead: %s" % (
        ("%.0f" % result["touches"]["median"])
        if result["touches"]["median"] is not None else "n/a"))
    lines.append("- One-and-done (one touch, nothing after): %d of %d (%.0f%%)."
                 % (result["touches"]["one_and_done"], result["answered"],
                    result["touches"]["one_and_done_pct"]))
    lines.append("")
    if result["won_by_band"]:
        lines.append("## Won rate by response time (your own data)")
        lines.append("")
        lines.append("| First reply | Leads | Won | Win rate |")
        lines.append("|---|---|---|---|")
        for band in result["won_by_band"]:
            note = ", small sample, read with care" if band["small_sample"] else ""
            lines.append("| %s | %d | %d | %.0f%%%s |" % (
                band["band"], band["n"], band["won"],
                band["win_rate_pct"], note))
        lines.append("")
        lines.append("These are your own leads, not a published study. A band "
                     "with few leads can mislead, that is why small samples "
                     "are flagged.")
        lines.append("")
    if result["leak_scenario"]:
        leak = result["leak_scenario"]
        lines.append("## Illustrative leak scenario (not a forecast)")
        lines.append("")
        lines.append("%d never-answered leads x %.0f%% close rate x $%.0f "
                     "average job = **$%.0f at stake**, if those leads had "
                     "behaved like your average lead. It is a scenario to "
                     "size the problem, not a promise of what you will earn "
                     "by replying faster."
                     % (leak["never_answered"], leak["close_rate"] * 100,
                        leak["job_value"], leak["at_stake"]))
        lines.append("")
    lines.append("## What to fix first")
    lines.append("")
    for index, fix in enumerate(result["fixes"], start=1):
        lines.append("%d. %s" % (index, fix))
    lines.append("")
    if result["row_problems"]:
        lines.append("## Rows that could not be used (%d)"
                     % len(result["row_problems"]))
        lines.append("")
        for problem in result["row_problems"]:
            lines.append("- %s" % problem)
        lines.append("")
    lines.append("## What this audit cannot tell you")
    lines.append("")
    lines.append("- Speed is not quality. A fast useless reply scores well here.")
    lines.append("- \"First response\" is whatever timestamp the export "
                 "records, a sent reply, a logged call, or an auto-reply. "
                 "The CSV cannot tell them apart.")
    lines.append("- Published research (HBR 2011: firms replying within an "
                 "hour were ~7x more likely to qualify a lead) describes "
                 "other companies in 2011. It is context, not your forecast.")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Audit speed-to-lead from a CSV export.")
    parser.add_argument("csv", help="CSV export: lead_id, created_at, "
                        "first_response_at, source, owner, won, touches")
    parser.add_argument("--goal", type=int, default=DEFAULT_GOAL_MINUTES,
                        help="reply goal in minutes (default 5)")
    parser.add_argument("--sla", type=int, default=DEFAULT_SLA_MINUTES,
                        help="reply SLA in minutes (default 60)")
    parser.add_argument("--open", default="09:00",
                        help="business opens HH:MM (default 09:00)")
    parser.add_argument("--close", default="17:00",
                        help="business closes HH:MM (default 17:00)")
    parser.add_argument("--days", default="mon-fri",
                        help="business days, e.g. mon-fri (default)")
    parser.add_argument("--tz", default="UTC",
                        help="business timezone, UTC or +HH:MM (default UTC)")
    parser.add_argument("--as-of", default=None,
                        help="snapshot time, e.g. '2026-11-12 12:00' "
                             "(default: now)")
    parser.add_argument("--job-value", type=float, default=None,
                        help="average job value in dollars, enables the "
                             "illustrative leak scenario")
    parser.add_argument("--close-rate", type=float, default=None,
                        help="your close rate 0-1, e.g. 0.25; needs --job-value")
    parser.add_argument("--out", default=None,
                        help="write the Markdown report to this file")
    parser.add_argument("--json", action="store_true",
                        help="print machine-readable JSON instead of Markdown")
    parser.add_argument("--version", action="version",
                        version="lead-response-audit %s" % VERSION)
    args = parser.parse_args(argv)

    try:
        open_at = parse_hhmm(args.open)
        close_at = parse_hhmm(args.close)
        if close_at <= open_at:
            raise AuditError("--close must be after --open")
        weekdays = parse_days(args.days)
        business_tz = parse_tz(args.tz)
        if args.close_rate is not None and not 0 < args.close_rate <= 1:
            raise AuditError("--close-rate must be between 0 and 1")
        if args.job_value is not None and args.job_value <= 0:
            raise AuditError("--job-value must be positive")
        if (args.job_value is None) != (args.close_rate is None):
            raise AuditError("--job-value and --close-rate go together")
        if args.as_of:
            as_of, _aware = parse_timestamp(args.as_of)
            if as_of is None:
                raise AuditError("cannot parse --as-of %r" % args.as_of)
            if as_of.tzinfo is None:
                as_of = as_of.replace(tzinfo=business_tz)
            else:
                as_of = as_of.astimezone(business_tz)
        else:
            as_of = datetime.now(business_tz)
        leads, problems = load_csv(args.csv, business_tz)
    except AuditError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    result = audit(leads, problems, as_of, goal=args.goal, sla=args.sla,
                   open_at=open_at, close_at=close_at, weekdays=weekdays,
                   job_value=args.job_value, close_rate=args.close_rate)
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
        print("report written to %s" % args.out)
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
