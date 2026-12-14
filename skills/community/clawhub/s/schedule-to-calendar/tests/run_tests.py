#!/usr/bin/env python3
"""Tests for schedule-to-calendar. Builds every answer-key events file, then checks the .ics against hand-worked
expected times AND against two independent libraries (icalendar + recurring_ical_events, dateutil), so the
skill's own reader isn't grading itself. Needs: pip install icalendar recurring-ical-events python-dateutil."""
import csv, json, os, subprocess, sys, tempfile, shutil
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import icalendar, recurring_ical_events
from dateutil import rrule as du

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, "..", "scripts")
EXP = os.path.join(HERE, "expected")
FIX = os.path.join(HERE, "fixtures")
OUT = tempfile.mkdtemp(prefix="s2c-")
results = []


def run(*args):
    return subprocess.run([sys.executable, *args], capture_output=True, text=True)


def build(name, *extra):
    out = os.path.join(OUT, name + ".ics")
    r = run(os.path.join(S, "build_calendar.py"), os.path.join(EXP, name + ".json"), "--out", out, "--stamp", "2027-01-01T00:00:00Z", *extra)
    return r, out


def instants(path, a="2026-01-01", b="2028-12-31"):
    cal = icalendar.Calendar.from_ical(open(path, "rb").read())
    occ = recurring_ical_events.of(cal).between(date.fromisoformat(a), date.fromisoformat(b))
    out = []
    for e in occ:
        s, en = e["DTSTART"].dt, e["DTEND"].dt
        if isinstance(s, datetime):
            out.append((str(e["SUMMARY"]), s.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), en.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")))
        else:
            out.append((str(e["SUMMARY"]), s.isoformat(), en.isoformat()))
    return sorted(out, key=lambda x: (x[1], x[0]))


def test(tid, desc, ok, detail=""):
    results.append((tid, desc, ok, detail))


# T1 school timetable: weekly repeats with half term skipped
r, p = build("timetable", "--csv", "google")
occ = instants(p)
test("T1", "timetable: 4 weekly lessons, 11 dates each, half term skipped (44 total)", r.returncode == 0 and len(occ) == 44
     and not any(o[1].startswith(("2027-02-15", "2027-02-17", "2027-02-19")) for o in occ), f"{len(occ)} dates")
maths = [o for o in occ if o[0] == "Maths"]
test("T2", "timetable: Maths at 09:00 UK time every Monday (09:00Z in winter)", all(o[1].endswith("T09:00Z") for o in maths)
     and maths[0][1] == "2027-01-04T09:00Z" and maths[-1][1] == "2027-03-22T09:00Z", f"{maths[0][1]} .. {maths[-1][1]}")
rows = list(csv.reader(open(p[:-4] + "-google.csv", encoding="utf-8")))
test("T3", "Google CSV: one row per date (44) with US date format", len(rows) == 45 and rows[1][1] == "01/04/2027" and rows[1][2] == "9:00 AM", f"{len(rows) - 1} rows")
chk = run(os.path.join(S, "check_ics.py"), p)
test("T4", "own checker says VALID", "VALID" in chk.stdout and chk.returncode == 0)

# T5-T7 shift rota: who, overnight across the clock change, split per person
r, p = build("rota", "--split-by", "who")
files = sorted(f for f in os.listdir(OUT) if f.startswith("rota-") and f.endswith(".ics"))
test("T5", "rota: one file per person (Ana, Priya, Tom)", files == ["rota-Ana.ics", "rota-Priya.ics", "rota-Tom.ics"], ", ".join(files))
tom = instants(os.path.join(OUT, "rota-Tom.ics"))
night = [o for o in tom if o[0] == "Shift: Night bake"][0]
test("T6", "overnight shift 22:00 Sat to 06:00 Sun ends next morning, across the clock change (7 hours)",
     night[1] == "2027-03-27T22:00Z" and night[2] == "2027-03-28T05:00Z", f"{night[1]} to {night[2]}")
test("T7", "build warns about the overnight end", "ends after midnight" in r.stdout)

# T8-T9 football fixtures: GMT then BST, tentative all-day TBC
r, p = build("fixtures")
occ = instants(p)
first = [o for o in occ if "Northgate" in o[0]]
test("T8", "fixtures: 10:30 kick-off is 10:30Z in January and 09:30Z after the clocks change",
     first[0][1] == "2027-01-09T10:30Z" and first[0][2] == "2027-01-09T12:00Z" and first[1][1] == "2027-04-03T09:30Z", f"{first[0][1]}, {first[1][1]}")
cal = icalendar.Calendar.from_ical(open(p, "rb").read())
tbc = [e for e in cal.walk("VEVENT") if "TBC" in str(e["SUMMARY"])][0]
test("T9", "TBC fixture is an all-day tentative event", str(tbc["STATUS"]) == "TENTATIVE" and not isinstance(tbc["DTSTART"].dt, datetime))

# T10 agenda in US Eastern time
r, p = build("agenda")
occ = instants(p)
test("T10", "agenda: 9:00 AM Eastern on 13 April 2027 is 13:00Z (daylight time)", occ[0][1] == "2027-04-13T13:00Z" and len(occ) == 3, occ[0][1])

# T11-T12 travel: flights across zones, hotel kept from the attached invite
r, p = build("booking")
occ = instants(p)
out = [o for o in occ if "EX123" in o[0]][0]
back = [o for o in occ if "EX124" in o[0]][0]
test("T11", "flights: departure and arrival each in their own zone (08:40Z-17:25Z; 22:55Z-06:50Z next day)",
     (out[1], out[2], back[1], back[2]) == ("2027-06-03T08:40Z", "2027-06-03T17:25Z", "2027-06-06T22:55Z", "2027-06-07T06:50Z"),
     f"{out[1]}-{out[2]}, {back[1]}-{back[2]}")
hotel = [o for o in occ if "Lakeview" in o[0]][0]
test("T12", "hotel: 3 nights as all-day 3-5 June (end exclusive 6 June), original UID kept",
     (hotel[1], hotel[2]) == ("2027-06-03", "2027-06-06") and "UID:LV-88213@lakeview.example" in open(p, encoding="utf-8").read())

# T13 monthly nth weekday with a skipped month, against dateutil
r, p = build("allotment")
occ = [o for o in instants(p) if o[0] == "Work party"]
ref = [d.date().isoformat() for d in du.rrule(du.MONTHLY, byweekday=du.SA(1), dtstart=datetime(2027, 2, 6), until=datetime(2027, 11, 30))
       if d.date() != date(2027, 8, 7)]
test("T13", "first Saturday monthly Feb-Nov without August: 9 dates, same as dateutil", [o[1][:10] for o in occ] == ref and len(occ) == 9,
     f"{len(occ)} dates")

# T14 appointment card (image source), two reminders
r, p = build("appointment")
cal = icalendar.Calendar.from_ical(open(p, "rb").read())
alarms = [str(a["TRIGGER"].dt) for e in cal.walk("VEVENT") for a in e.walk("VALARM")]
test("T14", "appointments: 30 and 20 minutes, reminders a day and an hour before",
     len(alarms) == 4 and "-1 day, 0:00:00" in alarms and instants(p)[0][2] == "2027-03-16T16:10Z", ", ".join(sorted(set(alarms))))

# T15 every built file: skill's own expansion == recurring_ical_events
same = True
for name in ("timetable", "fixtures", "agenda", "booking", "allotment", "appointment"):
    pth = os.path.join(OUT, name + ".ics")
    chk = run(os.path.join(S, "check_ics.py"), pth, "--list")
    own = sum(1 for ln in chk.stdout.splitlines() if ln.startswith("  "))
    same = same and own == len(instants(pth)) and "VALID" in chk.stdout
test("T15", "own checker lists the same number of dates as the independent library, all files VALID", same)

# T16 line folding and non-ASCII text survive exactly
d = {"calendar": {"timezone": "Europe/Paris"}, "events": [{"title": "Réunion d'équipe ☕ – café, croissants; ordre du jour", "start": "2027-05-04T08:30",
     "end": "2027-05-04T09:00", "description": "Ligne 1\nLigne 2, avec des virgules; et des points-virgules " + "é" * 120}]}
pth = os.path.join(OUT, "fold.json")
json.dump(d, open(pth, "w", encoding="utf-8"), ensure_ascii=False)
ics = os.path.join(OUT, "fold.ics")
run(os.path.join(S, "build_calendar.py"), pth, "--out", ics)
raw = open(ics, "rb").read()
lines_ok = all(len(l) <= 75 for l in raw.split(b"\r\n"))
ev = icalendar.Calendar.from_ical(raw).walk("VEVENT")[0]
test("T16", "lines folded to 75 bytes without breaking accents or emoji; text round-trips exactly",
     lines_ok and str(ev["SUMMARY"]) == d["events"][0]["title"] and str(ev["DESCRIPTION"]) == d["events"][0]["description"])

# T17-T20 errors and warnings
def bad(events, cal=None):
    pth = os.path.join(OUT, "bad.json")
    json.dump({"calendar": cal or {"timezone": "Europe/London"}, "events": events}, open(pth, "w"))
    return run(os.path.join(S, "build_calendar.py"), pth, "--out", os.path.join(OUT, "bad.ics"))
r = bad([{"title": "U12 v Northgate", "start": "2027-09-01T10:30", "weekday_label": "Sat"}])
test("T17", "weekday mismatch (9 Jan read as 1 Sep) stops the build", r.returncode != 0 and "is a Wednesday" in r.stdout, r.stdout.strip().splitlines()[0][:90])
r = bad([{"title": "x", "start": "2027-01-01T10:00"}], {"timezone": "Europe/Londn"})
test("T18", "unknown time zone stops the build with a fix", r.returncode != 0 and "IANA" in (r.stdout + r.stderr))
r = bad([{"title": "Early class", "start": "2027-03-28T01:30", "end": "2027-03-28T02:30"}])
test("T19", "a time that doesn't exist when clocks go forward is flagged", r.returncode == 0 and "doesn't exist" in r.stdout)
r = bad([{"title": "x", "start": "2027-01-04T09:00", "end": "2027-01-04T10:00", "repeat": {"freq": "weekly", "count": 3, "until": "2027-02-01"}}])
test("T20", "repeat with both count and until is refused", r.returncode != 0 and "count and until" in r.stdout)

# T21 a faulty file from another app
chk = run(os.path.join(S, "check_ics.py"), os.path.join(FIX, "broken.ics"))
o = chk.stdout
test("T21", "broken.ics: missing UID, end before start, duplicate UID found; Windows zone, LF and long line warned",
     chk.returncode == 1 and "no UID" in o and "at or before it starts" in o and "used by 2 events" in o and "Windows time zone" in o
     and "LF only" in o and "longer than 75" in o and "PROBLEMS FOUND" in o)

# T22 round trip: read an .ics back to events.json, rebuild, same IDs and dates
src = os.path.join(OUT, "timetable.ics")
dump = run(os.path.join(S, "read_sources.py"), src).stdout.split("\n", 1)[1]
rt = os.path.join(OUT, "roundtrip.json")
open(rt, "w").write(dump)
rp = os.path.join(OUT, "roundtrip.ics")
run(os.path.join(S, "build_calendar.py"), rt, "--out", rp, "--stamp", "2027-01-01T00:00:00Z")
uids = lambda f: sorted(l for l in open(f, encoding="utf-8").read().split("\r\n") if l.startswith("UID:"))
test("T22", "round trip .ics to events.json and back keeps UIDs and all 44 dates", uids(src) == uids(rp) and instants(src) == instants(rp))

# T23 Windows zone name from Outlook is converted when rebuilt
dump = json.loads(run(os.path.join(S, "read_sources.py"), os.path.join(FIX, "broken.ics")).stdout.split("\n", 1)[1])
call = [e for e in dump["events"] if e["title"] == "Call with supplier"][0]
test("T23", "Outlook's 'Eastern Standard Time' read back as America/New_York", (call.get("timezone") or dump["calendar"]["timezone"]) == "America/New_York")

# T24 readers: every format gives the text needed
txt = run(os.path.join(S, "read_sources.py"), *[os.path.join(FIX, f) for f in os.listdir(FIX)]).stdout
need = ["2027-03-27 (Sat) | Sat | Tom | 22:00 | 06:00", "Sat 3 Apr", "9:00 AM - 9:45 AM", "Departs 17:55 (Chicago time)",
        "LV-88213@lakeview.example", "first Saturday of every month", "look at it directly", "Friday | 14:00 | 15:00 | PE"]
missing = [n for n in need if n not in txt]
test("T24", "readers: CSV, Excel dates, PDF, HTML table, email body and attached invite, Word, image note", not missing, "missing: " + ", ".join(missing) if missing else "")

# T25 the embedded time zone definitions (what Outlook reads) match the time zone database at every change
def vtz_ok(path):
    cal = icalendar.Calendar.from_ical(open(path, "rb").read())
    checked = 0
    for vt in cal.walk("VTIMEZONE"):
        z = ZoneInfo(str(vt["TZID"]))
        for ob in vt.subcomponents:
            local = ob["DTSTART"].dt.replace(tzinfo=None)
            frm, to = ob["TZOFFSETFROM"].td, ob["TZOFFSETTO"].td
            instant = (local - frm).replace(tzinfo=timezone.utc)
            if instant.year < 2026:
                continue
            after = instant.astimezone(z).utcoffset()
            before = (instant - timedelta(minutes=1)).astimezone(z).utcoffset()
            if after != to or (frm != to and before != frm):
                return False, f"{vt['TZID']} {local}"
            checked += 1
    return checked > 0, f"{checked} changes checked"
okc, det = vtz_ok(os.path.join(OUT, "booking.ics"))
ok2, det2 = vtz_ok(os.path.join(OUT, "fixtures.ics"))
test("T25", "embedded time zone rules (London, Chicago) match the time zone database at every clock change", okc and ok2, det + "; " + det2)

# T26 an Outlook .ics with a Windows zone name: checker errors, --events-json fixes it in one step
broken = os.path.join(OUT, "outlook.ics")
open(broken, "w", newline="").write("\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Microsoft Corporation//Outlook 16.0 MIMEDIR//EN",
    "BEGIN:VEVENT", "UID:abc123", "DTSTAMP:20270101T090000Z", "DTSTART;TZID=Pacific Standard Time:20270210T143000",
    "DTEND;TZID=Pacific Standard Time:20270210T151500", "SUMMARY:Dental cleaning", "END:VEVENT", "END:VCALENDAR", ""]))
before = run(os.path.join(S, "check_ics.py"), broken)
ej = os.path.join(OUT, "outlook.json")
run(os.path.join(S, "read_sources.py"), broken, "--events-json", ej)
fixed = os.path.join(OUT, "outlook-fixed.ics")
run(os.path.join(S, "build_calendar.py"), ej, "--out", fixed)
after = run(os.path.join(S, "check_ics.py"), fixed)
test("T26", "Outlook Windows zone: checker reports an error; --events-json + rebuild gives a VALID file at 22:30Z with the same UID",
     before.returncode == 1 and "VALID" in after.stdout and instants(fixed)[0][1] == "2027-02-10T22:30Z" and "UID:abc123" in open(fixed).read())

# T27 listing in the person's own zone shows a US-only clock change
lst = run(os.path.join(S, "check_ics.py"), os.path.join(OUT, "agenda.ics"), "--list", "--tz", "Europe/London").stdout
test("T27", "--tz Europe/London lists the 9:00 AM Eastern keynote at 14:00 London time", "Tue 13 Apr 2027 14:00-14:45" in lst)

# T28 review table shows assumptions, tentative status and reminders
d = {"calendar": {"timezone": "Europe/Rome", "default_reminders": [120]}, "events": [
    {"title": "Reception", "start": "2027-09-18T17:00", "end": "2027-09-18T23:59", "check": "end time assumed: invitation says until late"},
    {"title": "Transfers (times TBC)", "start": "2027-09-16", "all_day": True, "status": "tentative", "reminders": []}]}
pth = os.path.join(OUT, "review.json")
json.dump(d, open(pth, "w"))
run(os.path.join(S, "build_calendar.py"), pth, "--out", os.path.join(OUT, "review.ics"))
rv = open(os.path.join(OUT, "review-review.md"), encoding="utf-8").read()
test("T28", "review table shows the assumption, the tentative status and the reminders",
     "end time assumed" in rv and "tentative" in rv and "2 h before" in rv and "| none |" in rv)

shutil.rmtree(OUT)
w = max(len(r[1]) for r in results)
for tid, desc, ok, det in results:
    print(f"{'PASS' if ok else 'FAIL'}  {tid:4} {desc}" + (f"  [{det}]" if det else ""))
print(f"\n{sum(r[2] for r in results)} of {len(results)} passed")
sys.exit(0 if all(r[2] for r in results) else 1)
