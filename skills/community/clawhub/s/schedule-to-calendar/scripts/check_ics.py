#!/usr/bin/env python3
"""Check that a calendar file (.ics) will import cleanly, and list what it contains.

    python check_ics.py schedule.ics [more.ics ...] [--list] [--from 2027-01-01 --to 2027-03-31]

Works on any iCalendar file, not only ones this skill made. Errors are things calendar apps reject or get wrong
(missing start or ID, end before start, an unknown or Windows-only time zone name that the file doesn't define,
broken repeat rules, duplicate IDs). Warnings are things some apps handle and others don't (a standard time zone
name used without its definition, bare line feeds, over-long lines, repeat end dates not in UTC). It prints VALID
when there are no errors. --list shows every date the events fall on, repeats expanded; add --tz Europe/London to
show the times as someone in that zone will see them (useful for travellers and remote attendees).
Standard library only.
"""
import argparse, os, sys
from collections import Counter
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from calendar_core import CalendarError, WINDOWS_ZONES, iana, expand, ics_value_to_dt, parse_ics, parse_rrule, prop, props, tz, unescape

FREQS = {"SECONDLY", "MINUTELY", "HOURLY", "DAILY", "WEEKLY", "MONTHLY", "YEARLY"}


def check(path):
    errors, warnings, rows = [], [], []
    raw = open(path, "rb").read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return [f"{path}: not UTF-8 text"], [], []
    if not text.lstrip().upper().startswith("BEGIN:VCALENDAR"):
        errors.append("doesn't start with BEGIN:VCALENDAR")
    if "END:VCALENDAR" not in text.upper():
        errors.append("no END:VCALENDAR (file cut short?)")
    if "\n" in text and "\r\n" not in text:
        warnings.append("lines end with LF only; the standard asks for CRLF (most apps cope)")
    long_lines = sum(1 for ln in text.replace("\r\n", "\n").split("\n") if len(ln.encode("utf-8")) > 75)
    if long_lines:
        warnings.append(f"{long_lines} line(s) longer than 75 bytes (not folded)")
    cal = parse_ics(text)
    if cal["calendar"].get("VERSION") != "2.0":
        errors.append("VERSION:2.0 missing")
    if "PRODID" not in cal["calendar"]:
        warnings.append("PRODID missing")
    if not cal["events"]:
        warnings.append("no events in the file")
    ids = Counter()
    for i, ev in enumerate(cal["events"], 1):
        _, title = prop(ev, "SUMMARY")
        title = unescape(title) if title else "(no title)"
        ref = f"event {i} '{title}'"
        p_uid, v_uid = prop(ev, "UID")
        _, rid = prop(ev, "RECURRENCE-ID")
        if not v_uid:
            errors.append(f"{ref}: no UID")
        elif not rid:
            ids[v_uid] += 1
        if not prop(ev, "DTSTAMP")[1]:
            errors.append(f"{ref}: no DTSTAMP")
        ps, vs = prop(ev, "DTSTART")
        if not vs:
            errors.append(f"{ref}: no DTSTART")
            continue
        try:
            start, zs = ics_value_to_dt(ps, vs)
        except CalendarError as x:
            errors.append(f"{ref}: {x}")
            continue
        for zname in {zs, (prop(ev, 'DTEND')[0] or {}).get("TZID")} - {None, "UTC"}:
            if zname not in cal["timezones"]:
                if zname in WINDOWS_ZONES:
                    errors.append(f"{ref}: uses the Windows time zone name '{zname}' without defining it; Outlook reads it, Google "
                                  f"and Apple may show the wrong time. Rebuild with {WINDOWS_ZONES[zname]} (read_sources.py converts it)")
                    continue
                try:
                    tz(zname)
                    warnings.append(f"{ref}: time zone {zname} is used but not defined in the file (Google copes; Outlook may not)")
                except CalendarError:
                    errors.append(f"{ref}: time zone '{zname}' is neither defined in the file nor a known zone name")
        pe, ve = prop(ev, "DTEND")
        _, vd = prop(ev, "DURATION")
        end = None
        if ve:
            try:
                end, _ze = ics_value_to_dt(pe, ve)
            except CalendarError as x:
                errors.append(f"{ref}: {x}")
            if end is not None and isinstance(end, datetime) != isinstance(start, datetime):
                errors.append(f"{ref}: DTSTART and DTEND mix a date with a date-time")
                end = None
            if end is not None and end <= start and not (isinstance(start, date) and not isinstance(start, datetime) and end == start):
                errors.append(f"{ref}: ends ({ve}) at or before it starts ({vs})")
        elif vd:
            pass
        rr = [v for _, v in props(ev, "RRULE")]
        occ = [start]
        if rr:
            rule = parse_rrule(rr[0])
            if rule.get("FREQ") not in FREQS:
                errors.append(f"{ref}: repeat rule has no valid FREQ ({rr[0]})")
                rule = None
            elif "COUNT" in rule and "UNTIL" in rule:
                errors.append(f"{ref}: repeat rule has both COUNT and UNTIL")
                rule = None
            if rule and "UNTIL" in rule and isinstance(start, datetime) and zs and zs != "UTC" and not rule["UNTIL"].endswith("Z"):
                warnings.append(f"{ref}: repeat end date should be in UTC (ending in Z) when the start has a time zone")
            if rule:
                ex = []
                for pex, vex in props(ev, "EXDATE"):
                    for v in vex.split(","):
                        try:
                            d, _ = ics_value_to_dt(pex, v)
                            ex.append(d.date() if isinstance(d, datetime) else d)
                        except CalendarError:
                            errors.append(f"{ref}: bad EXDATE {v}")
                try:
                    occ = expand(start, rule, exdates=ex)
                    if not occ:
                        errors.append(f"{ref}: repeat rule produces no dates")
                except CalendarError as x:
                    warnings.append(f"{ref}: {x}; dates not listed")
        length = (end - start) if end is not None else timedelta(0)
        _, status = prop(ev, "STATUS")
        _, loc = prop(ev, "LOCATION")
        for o in occ:
            rows.append((o, o + length, title, unescape(loc) if loc else "", zs or "", status or "", bool(rr)))
    for u, n in ids.items():
        if n > 1:
            errors.append(f"UID {u} is used by {n} events (apps keep only one)")
    return errors, warnings, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--from", dest="frm")
    ap.add_argument("--to")
    ap.add_argument("--tz", help="show listed times in this IANA time zone")
    a = ap.parse_args()
    bad = False
    for path in a.files:
        errors, warnings, rows = check(path)
        events = len({(r[2], r[6]) for r in rows})
        print(f"== {path}: {len(rows)} date(s)" + (f", {rows and min(str(r[0])[:10] for r in rows)} to {rows and max(str(r[0])[:10] for r in rows)}" if rows else ""))
        for e in errors:
            print("ERROR  ", e)
        for w in warnings:
            print("WARNING", w)
        if a.list:
            lo = a.frm or "0000"
            hi = a.to or "9999"
            for s, en, title, loc, zone, status, rep in sorted(rows, key=lambda r: str(r[0])):
                k = str(s)[:10]
                if lo <= k <= hi:
                    shown = zone
                    if isinstance(s, datetime) and a.tz and zone:
                        z0 = tz(iana(zone))
                        s = s.replace(tzinfo=z0).astimezone(tz(a.tz)).replace(tzinfo=None)
                        en = en.replace(tzinfo=z0).astimezone(tz(a.tz)).replace(tzinfo=None)
                        shown = a.tz
                    when = f"{s:%a %d %b %Y}" if not isinstance(s, datetime) else f"{s:%a %d %b %Y %H:%M}-{en:%H:%M}"
                    zone = shown
                    print(f"  {when}  {title}" + (f" @ {loc}" if loc else "") + (f" [{zone}]" if zone and zone != "UTC" else "")
                          + (" (repeat)" if rep else "") + (f" {status}" if status and status != "CONFIRMED" else ""))
        print("VALID" if not errors else "PROBLEMS FOUND")
        bad = bad or bool(errors)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
