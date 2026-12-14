#!/usr/bin/env python3
"""Build a calendar file (.ics) from events.json, with time zones, repeats and reminders, and check it first.

    python build_calendar.py events.json [--out schedule.ics] [--csv google|outlook] [--only "Sam"] [--split-by who]
                             [--review review.md] [--stamp 2027-01-01T00:00:00Z] [--strict]

events.json is described in references/events-format.md. The .ics opens in Google Calendar, Apple Calendar, Outlook
and any app that reads iCalendar (RFC 5545). Each event gets a stable ID made from its title, start and person, so a
corrected file can replace an earlier import instead of adding a second copy (how far apps honour this varies).
--csv also writes the Google Calendar or Outlook import CSV (repeats are written out as separate rows there).
--only keeps one person's events (rotas, team fixtures); --split-by writes one file per person or category.
Before writing, it checks every event and prints problems: errors stop the build, warnings are listed in the
review table for the person to confirm. Standard library only (Python 3.9+; on Windows, `pip install tzdata` once).
"""
import argparse, csv, json, os, re, sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from calendar_core import (CalendarError, iana, build_rrule, escape, expand, fmt_date, fmt_local, fmt_utc, fold, is_utc,
                           local_issue, parse_dt, parse_rrule, tz, uid, vtimezone, DAYS, day_code)

STATUSES = {"confirmed": "CONFIRMED", "tentative": "TENTATIVE", "cancelled": "CANCELLED", "canceled": "CANCELLED"}


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)
    if isinstance(data, list):
        data = {"calendar": {}, "events": data}
    if not isinstance(data.get("events"), list) or not data["events"]:
        raise CalendarError("events.json needs an \"events\" list with at least one event")
    return data


def normalise(data):
    """Validate and complete every event. Returns (events, errors, warnings)."""
    cal = data.get("calendar") or {}
    default_tz = iana(cal.get("timezone")) or "UTC"
    if cal.get("timezone"):
        cal["timezone"] = default_tz
    tz(default_tz)
    default_len = int(cal.get("default_duration_minutes", 60))
    default_rem = cal.get("default_reminders")
    out, errors, warnings = [], [], []
    for i, raw in enumerate(data["events"], 1):
        ref = f"event {i}" + (f" ({raw.get('title')})" if raw.get("title") else "")
        e = dict(raw)
        e["_n"], e["_notes"] = i, []
        try:
            if not str(e.get("title", "")).strip():
                raise CalendarError("has no title")
            zone = iana(e.get("timezone")) or default_tz
            tz(zone)
            e["_tz"] = zone
            if "start" not in e:
                raise CalendarError("has no start")
            s = parse_dt(e["start"])
            all_day = bool(e.get("all_day")) or not isinstance(s, datetime)
            if all_day and isinstance(s, datetime):
                s = s.date()
            if all_day:
                last = parse_dt(e["end"], "end") if e.get("end") else s
                last = last.date() if isinstance(last, datetime) else last
                if last < s:
                    raise CalendarError(f"ends ({last}) before it starts ({s})")
                e["_start"], e["_end"] = s, last + timedelta(days=1)  # .ics end date is exclusive
            else:
                if e.get("end"):
                    en = parse_dt(e["end"], "end")
                    if not isinstance(en, datetime):
                        raise CalendarError("start has a time but end is only a date: give both times, or mark all_day")
                    if e.get("end_timezone"):
                        e["end_timezone"] = iana(e["end_timezone"])
                    if e.get("end_timezone") and e["end_timezone"] != zone:  # e.g. a flight landing in another zone
                        tz(e["end_timezone"])
                        if e.get("repeat"):
                            raise CalendarError("end_timezone can't be combined with repeat")
                        e["_end_wall"] = en
                        en = en.replace(tzinfo=tz(e["end_timezone"])).astimezone(tz(zone)).replace(tzinfo=None)
                elif e.get("duration_minutes"):
                    en = s + timedelta(minutes=int(e["duration_minutes"]))
                else:
                    en = s + timedelta(minutes=default_len)
                    e["_notes"].append(f"no end time given: assumed {default_len} minutes")
                if en <= s:
                    if en.date() == s.date() and e.get("end") and en.time() < s.time():
                        en += timedelta(days=1)  # overnight shift written as 22:00-06:00
                        e["_notes"].append("ends after midnight: end moved to the next day")
                    else:
                        raise CalendarError(f"ends ({en}) at or before it starts ({s})")
                if not is_utc(zone) and not e.get("_end_wall"):
                    z = tz(zone)
                    real = en.replace(tzinfo=z).astimezone(timezone.utc) - s.replace(tzinfo=z).astimezone(timezone.utc)
                    if real != en - s:
                        h = lambda td: f"{td.total_seconds() / 3600:g} hours"
                        e["_notes"].append(f"the clocks change during this event: it lasts {h(real)}, not {h(en - s)}")
                if en - s > timedelta(hours=24) and not e.get("long_ok"):
                    e["_notes"].append(f"lasts {en - s}: check the end time")
                for label, t in (("start", s), ("end", en)):
                    issue = local_issue(t, zone)
                    if issue == "gap":
                        e["_notes"].append(f"{label} {t:%H:%M} doesn't exist on {t:%d %b %Y} in {zone} (clocks go forward)")
                    elif issue == "fold":
                        e["_notes"].append(f"{label} {t:%H:%M} happens twice on {t:%d %b %Y} in {zone} (clocks go back)")
                e["_start"], e["_end"] = s, en
            e["_all_day"] = all_day
            wl = e.get("weekday_label")
            if wl:
                want = day_code(wl)
                got = DAYS[(e["_start"]).weekday()]
                if want != got:
                    raise CalendarError(f"source says {wl} but {e['_start']:%d %b %Y} is a {e['_start']:%A}: check the date "
                                        "(day/month order or year)")
            rep = e.get("repeat")
            if rep:
                e["_rrule"] = build_rrule(rep, e["_start"], zone)
                ex = []
                for x in rep.get("except") or []:
                    d = parse_dt(x, "repeat.except")
                    d = d.date() if isinstance(d, datetime) else d
                    ex.append(d)
                e["_except"] = ex
                occ = expand(e["_start"], parse_rrule(e["_rrule"]), exdates=ex)
                if not occ:
                    raise CalendarError("repeat rule produces no dates")
                e["_occ"] = occ
                if not rep.get("count") and not rep.get("until"):
                    e["_notes"].append("repeats with no end date")
                if rep.get("days") and not e["_all_day"] and DAYS[e["_start"].weekday()] not in [day_code(d) for d in rep["days"]]:
                    e["_notes"].append("first date isn't one of the repeat days: some apps add it as an extra date")
            else:
                e["_occ"] = [e["_start"]]
            st = str(e.get("status", "confirmed")).lower()
            if st not in STATUSES:
                raise CalendarError(f"status '{e.get('status')}' must be confirmed, tentative or cancelled")
            e["_status"] = STATUSES[st]
            rem = e.get("reminders", default_rem)
            e["_reminders"] = [int(r) for r in (rem or [])]
            for n in e["_notes"]:
                warnings.append(f"{ref}: {n}")
            out.append(e)
        except CalendarError as x:
            errors.append(f"{ref}: {x}")
        except (TypeError, ValueError) as x:
            errors.append(f"{ref}: {x}")
    seen = Counter((e["title"].strip().lower(), str(e["_start"]), e.get("who")) for e in out)
    for k, n in seen.items():
        if n > 1:
            warnings.append(f"'{k[0]}' at {k[1]} appears {n} times: duplicate rows?")
    by_who = defaultdict(list)
    for e in out:
        if not e["_all_day"] and e["_status"] != "CANCELLED":
            for o in e["_occ"][:400]:
                by_who[e.get("who")].append((o, o + (e["_end"] - e["_start"]), e["title"]))
    for who, items in by_who.items():
        items.sort()
        for a, b in zip(items, items[1:]):
            if b[0] < a[1] and a[2] != b[2]:
                warnings.append(f"overlap{' for ' + who if who else ''}: '{a[2]}' and '{b[2]}' on {b[0]:%d %b %Y %H:%M}")
                break
    return out, errors, warnings


def dt_lines(name, value, zone, all_day):
    if all_day:
        return f"{name};VALUE=DATE:{fmt_date(value)}"
    if is_utc(zone):
        return f"{name}:{fmt_utc(value.replace(tzinfo=timezone.utc))}"
    return f"{name};TZID={zone}:{fmt_local(value)}"


def event_uid(e, calname):
    return e.get("uid") or uid(calname, e["title"].strip().lower(), e["_start"], e.get("who") or "")


def to_ics(events, cal, stamp):
    name = cal.get("name") or "Schedule"
    zones = sorted({e["_tz"] for e in events if not e["_all_day"] and not is_utc(e["_tz"])}
                   | {e["end_timezone"] for e in events if e.get("_end_wall") and not is_utc(e["end_timezone"])})
    years = [o.year for e in events for o in e["_occ"]] + [e["_start"].year for e in events]
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//schedule-to-calendar//EN", "CALSCALE:GREGORIAN",
             "METHOD:PUBLISH", f"X-WR-CALNAME:{escape(name)}"]
    if cal.get("timezone") and not is_utc(cal["timezone"]):
        lines.append(f"X-WR-TIMEZONE:{cal['timezone']}")
    for z in zones:
        lines += vtimezone(z, min(years) - 1, max(years) + 1)
    for e in events:
        lines += ["BEGIN:VEVENT", f"UID:{event_uid(e, name)}", f"DTSTAMP:{stamp}",
                  dt_lines("DTSTART", e["_start"], e["_tz"], e["_all_day"]),
                  (dt_lines("DTEND", e["_end_wall"], e["end_timezone"], False) if e.get("_end_wall")
                   else dt_lines("DTEND", e["_end"], e["_tz"], e["_all_day"])),
                  f"SUMMARY:{escape(e['title'].strip())}"]
        if e.get("location"):
            lines.append(f"LOCATION:{escape(e['location'])}")
        desc = e.get("description") or ""
        if e.get("who"):
            desc = (f"{e['who']}\n" + desc).strip()
        if desc:
            lines.append(f"DESCRIPTION:{escape(desc)}")
        if e.get("url"):
            lines.append(f"URL:{e['url']}")
        if e.get("category"):
            lines.append(f"CATEGORIES:{escape(e['category'])}")
        lines.append(f"STATUS:{e['_status']}")
        if e["_all_day"]:
            lines.append("TRANSP:TRANSPARENT")
        if e.get("_rrule"):
            lines.append(f"RRULE:{e['_rrule']}")
            for d in e.get("_except", []):
                if e["_all_day"]:
                    lines.append(f"EXDATE;VALUE=DATE:{fmt_date(d)}")
                else:
                    t = datetime.combine(d, e["_start"].time())
                    lines.append(dt_lines("EXDATE", t, e["_tz"], False))
        for m in e["_reminders"]:
            lines += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{escape(e['title'].strip())}",
                      f"TRIGGER:-PT{m}M" if m < 1440 or m % 1440 else f"TRIGGER:-P{m // 1440}D", "END:VALARM"]
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold(l) for l in lines) + "\r\n"


def occurrences(e):
    length = e["_end"] - e["_start"]
    return [(o, o + length) for o in e["_occ"]]


def write_csv(events, path, flavour):
    if flavour == "google":
        head = ["Subject", "Start Date", "Start Time", "End Date", "End Time", "All Day Event", "Description", "Location", "Private"]
    else:
        head = ["Subject", "Start Date", "Start Time", "End Date", "End Time", "All day event", "Reminder on/off",
                "Reminder Date", "Reminder Time", "Description", "Location", "Private"]
    rows = 0
    with open(path, "w", newline="", encoding="utf-8-sig" if flavour == "outlook" else "utf-8") as f:
        w = csv.writer(f)
        w.writerow(head)
        for e in events:
            if e["_status"] == "CANCELLED":
                continue
            for s, en in occurrences(e):
                if e["_all_day"]:
                    en = en - timedelta(days=1)  # CSV end dates are inclusive
                d = lambda x: x.strftime("%m/%d/%Y")
                t = lambda x: "" if e["_all_day"] else x.strftime("%I:%M %p").lstrip("0")
                desc = ((e.get("who") + "\n") if e.get("who") else "") + (e.get("description") or "")
                if flavour == "google":
                    w.writerow([e["title"].strip(), d(s), t(s), d(en), t(en), "True" if e["_all_day"] else "False",
                                desc.strip(), e.get("location", ""), "True"])
                else:
                    r = e["_reminders"][0] if e["_reminders"] else None
                    rt = (s - timedelta(minutes=r)) if (r is not None and not e["_all_day"]) else None
                    w.writerow([e["title"].strip(), d(s), t(s), d(en), t(en), "True" if e["_all_day"] else "False",
                                "True" if rt else "False", d(rt) if rt else "", t(rt) if rt else "",
                                desc.strip(), e.get("location", ""), "True"])
                rows += 1
    return rows


def _rem_words(m):
    if m and m % 1440 == 0:
        return f"{m // 1440} day{'s' if m > 1440 else ''} before"
    if m and m % 60 == 0:
        return f"{m // 60} h before"
    return f"{m} min before"


def review_md(events, warnings, cal, total):
    L = [f"# {cal.get('name') or 'Schedule'}: events to check before importing", "",
         f"Time zone: {cal.get('timezone') or 'UTC'}. {len(events)} event(s), {total} date(s) in total.", "",
         "| # | Title | When | Repeats | Where | Who | Reminders | Check |", "|---|---|---|---|---|---|---|---|"]
    for e in events:
        if e["_all_day"]:
            last = e["_end"] - timedelta(days=1)
            when = f"{e['_start']:%a %d %b %Y}" + (f" to {last:%a %d %b %Y}" if last != e["_start"] else "") + " (all day)"
        else:
            if e.get("_end_wall"):
                ew = e["_end_wall"]
                when = (f"{e['_start']:%a %d %b %Y %H:%M} {e['_tz']} to " + ("" if ew.date() == e["_start"].date() else f"{ew:%a %d %b} ")
                        + f"{ew:%H:%M} {e['end_timezone']}")
            else:
                when = f"{e['_start']:%a %d %b %Y %H:%M}-{e['_end']:%H:%M}" + ("" if e["_end"].date() == e["_start"].date() else f" (+{(e['_end'].date() - e['_start'].date()).days}d)")
                if e["_tz"] != (cal.get("timezone") or "UTC"):
                    when += f" {e['_tz']}"
        reps = ""
        if e.get("_rrule"):
            reps = f"{len(e['_occ'])} dates, last {e['_occ'][-1]:%d %b %Y}"
            if e.get("_except"):
                reps += f"; skips {', '.join(f'{d:%d %b}' for d in e['_except'])}"
        flags = list(e["_notes"]) + ([str(e["check"])] if e.get("check") else [])
        if e["_status"] != "CONFIRMED":
            flags.append(e["_status"].lower())
        note = "; ".join(flags)
        rem = ", ".join(_rem_words(m) for m in e["_reminders"]) or "none"
        cell = lambda x: str(x or "").replace("|", "/").replace("\n", " ")
        L.append(f"| {e['_n']} | {cell(e['title'])} | {when} | {reps} | {cell(e.get('location'))} | {cell(e.get('who'))} | {rem} | {cell(note)} |")
    other = [w for w in warnings if not w.startswith("event ")]
    if other:
        L += ["", "**Also check:**", ""] + [f"- {w}" for w in other]
    return "\n".join(L) + "\n"


def safe(name):
    return re.sub(r"[^\w.-]+", "_", str(name)).strip("_") or "calendar"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("events")
    ap.add_argument("--out", default="schedule.ics")
    ap.add_argument("--csv", choices=["google", "outlook"], action="append", default=[])
    ap.add_argument("--only", help="keep only events whose 'who' matches (case-insensitive)")
    ap.add_argument("--split-by", choices=["who", "category"])
    ap.add_argument("--review", help="Markdown review table (default: next to --out)")
    ap.add_argument("--stamp", help="DTSTAMP to write, e.g. 2027-01-01T00:00:00Z (default: now)")
    ap.add_argument("--strict", action="store_true", help="treat warnings as errors")
    a = ap.parse_args()
    try:
        data = load(a.events)
        cal = data.get("calendar") or {}
        events, errors, warnings = normalise(data)
    except (CalendarError, json.JSONDecodeError) as x:
        sys.exit(f"ERROR   {x}")
    for x in errors:
        print("ERROR  ", x)
    for x in warnings:
        print("WARNING", x)
    if errors or (a.strict and warnings):
        sys.exit(f"Not written: fix the {len(errors)} error(s)" + (f" and {len(warnings)} warning(s)" if a.strict else "") + " in the events file")
    if a.only:
        events = [e for e in events if str(e.get("who", "")).strip().lower() == a.only.strip().lower()]
        if not events:
            sys.exit(f"ERROR   no events for '{a.only}'")
    stamp = a.stamp.replace("-", "").replace(":", "") if a.stamp else datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    groups = {None: events}
    if a.split_by:
        groups = defaultdict(list)
        for e in events:
            groups[e.get(a.split_by) or "unassigned"].append(e)
    base, ext = os.path.splitext(a.out)
    for key, evs in groups.items():
        out = a.out if key is None else f"{base}-{safe(key)}{ext or '.ics'}"
        c = dict(cal)
        if key is not None:
            c["name"] = f"{cal.get('name') or 'Schedule'} - {key}"
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="") as f:
            f.write(to_ics(evs, c, stamp))
        total = sum(len(e["_occ"]) for e in evs)
        first = min(str(e["_start"])[:10] for e in evs)
        last = max(str(e["_occ"][-1])[:10] for e in evs)
        print(f"Written {out}: {len(evs)} event(s), {total} date(s), {first} to {last}")
        for fl in a.csv:
            p = os.path.splitext(out)[0] + f"-{fl}.csv"
            print(f"Written {p}: {write_csv(evs, p, fl)} row(s) for {'Google Calendar' if fl == 'google' else 'Outlook'} import")
    rv = a.review or base + "-review.md"
    with open(rv, "w", encoding="utf-8") as f:
        f.write(review_md(events, warnings, cal, sum(len(e["_occ"]) for e in events)))
    print(f"Written {rv}: show this table to the person before they import")
    print(f"Next: python check_ics.py {a.out if not a.split_by else base + '-*' + (ext or '.ics')}")


if __name__ == "__main__":
    main()
