"""Functions for build_calendar.py (moved out to keep the script under the size limit; edit them here)."""
from calendar_core import (CalendarError, iana, build_rrule, escape, expand, fmt_date, fmt_local, fmt_utc, fold, is_utc,
                           local_issue, parse_dt, parse_rrule, tz, uid, vtimezone, DAYS, day_code)
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

STATUSES = {"confirmed": "CONFIRMED", "tentative": "TENTATIVE", "cancelled": "CANCELLED", "canceled": "CANCELLED"}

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
