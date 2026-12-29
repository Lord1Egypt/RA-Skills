#!/usr/bin/env python3
"""Build a mileage log for taxes from Google Timeline, GPS tracks, a calendar and CSV logs, and work out the claim
at the IRS standard mileage rate (US) or HMRC approved mileage rates (UK).

    python mileage_log.py Timeline.json --country us --calendar work.ics --out mileage/
    python mileage_log.py "2025_MARCH.json" "2025_APRIL.json" --country uk --business-place "Acme Ltd" --out mileage/
    python mileage_log.py trips.csv drive1.gpx --country us --from 2026-01-01 --to 2026-12-31 --out mileage/

Trips are sorted into business (a calendar appointment, a named business place, or marked in a CSV), commute (home
to the regular workplace), personal or review (needs a decision). Only driving counts, unless --vehicle bike.
Writes mileage-log.csv (one row per trip) and mileage-report.md (totals per tax year and what still needs a
purpose). Standard library only; nothing is uploaded.
"""
import argparse
import csv
import os
import re
import sys
from collections import defaultdict
from datetime import date, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ics_events import read_ics  # noqa: E402
from trip_sources import DRIVE, haversine, read_source  # noqa: E402

KM_PER_MI = 1.609344
# IRS business standard mileage rate, cents per mile: (first day, rate). Sources in references/rates.md.
IRS_BUSINESS = [(date(2022, 1, 1), 58.5), (date(2022, 7, 1), 62.5), (date(2023, 1, 1), 65.5), (date(2024, 1, 1), 67.0),
                (date(2025, 1, 1), 70.0), (date(2026, 1, 1), 72.5), (date(2026, 7, 1), 76.0)]
IRS_LATEST = date(2026, 12, 31)
HMRC = {"car": (45, 25), "motorcycle": (24, 24), "bike": (20, 20)}  # pence per mile: first 10,000 / after, per tax year


def irs_rate(d):
    rate = None
    for start, r in IRS_BUSINESS:
        if d >= start:
            rate = r
    return rate


def uk_tax_year(d):
    y = d.year if (d.month, d.day) >= (4, 6) else d.year - 1
    return f"{y}-{str(y + 1)[2:]}"


LOCAL = None  # set from --tz in main()


def local(dt):
    """A trip's own local time: keep an offset the source recorded (on-device Timeline, CSV); convert UTC-only
    sources (Takeout, GPX) to --tz, or this computer's zone."""
    if dt.utcoffset() and dt.utcoffset().total_seconds() != 0:
        return dt
    return dt.astimezone(LOCAL) if LOCAL else dt.astimezone()


def shown(dt, trip_dt):
    """An appointment time as the person saw it: in the trip's own recorded zone when it has one (no --tz)."""
    return dt.astimezone(trip_dt.tzinfo) if not LOCAL and trip_dt.utcoffset() else local(dt)


def parse_point(s):
    try:
        lat, lon = (float(x) for x in s.split(",")[:2])
        return lat, lon
    except ValueError:
        sys.exit(f"expected 'lat,lon', got {s!r}")


def near(p, q, m=300):
    return p is not None and q is not None and haversine(p, q) * 1000 <= m


def classify(t, a, events, home, work):
    """Return (category, purpose, why)."""
    if t.get("category") in ("business", "commute", "personal"):
        return t["category"], t.get("purpose", ""), "from the CSV"
    ends = (t.get("from_type", ""), t.get("to_type", ""))
    fh = ends[0] == "HOME" or near(t.get("from_pt"), home)
    th = ends[1] == "HOME" or near(t.get("to_pt"), home)
    fw = ends[0] in ("WORK", "WORKPLACE") or near(t.get("from_pt"), work)
    tw = ends[1] in ("WORK", "WORKPLACE") or near(t.get("to_pt"), work)
    if (fh and tw) or (fw and th):  # commuting stays commuting even on a day with an appointment
        return "commute", "", "home to regular workplace (not deductible)"
    day = lambda x: x.astimezone(timezone.utc).date()  # noqa: E731
    near_events = {id(ev): ev for k in {day(t["start"]) + timedelta(days=i) for i in (-1, 0, 1)} | {day(t["end"])} for ev in events.get(k, [])}
    for s, e, summary, loc in sorted(near_events.values(), key=lambda ev: ev[0]):
        if s - timedelta(minutes=90) <= t["end"] <= s + timedelta(minutes=15):
            return "business", summary, f"arrives for '{summary}' at {shown(s, t['end']):%H:%M}"
        if e - timedelta(minutes=15) <= t["start"] <= e + timedelta(minutes=90):
            return "business", f"Return from {summary}", f"leaves after '{summary}' ended at {shown(e, t['start']):%H:%M}"
    for name in a.business_place:
        m = re.fullmatch(r"\s*(?:(.*?)\s*=)?\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*", name)
        if m:  # coordinates, optionally "Label=lat,lon": on-device Timeline exports have no place names
            p, label = (float(m.group(2)), float(m.group(3))), m.group(1) or f"location {m.group(2)}, {m.group(3)}"
            if near(t.get("to_pt"), p) or near(t.get("from_pt"), p):
                return "business", t.get("purpose") or f"Visit: {label}", f"within 300 m of business place {label}"
            continue
        if name.lower() in t.get("to", "").lower() or name.lower() in t.get("from", "").lower():
            other = t["to"] if name.lower() in t.get("to", "").lower() else t["from"]
            return "business", t.get("purpose") or f"Visit: {other}", f"matches business place '{name}'"
    if t.get("purpose"):
        return "business", t["purpose"], "purpose given in the CSV"
    return "review", "", "no appointment or business place matched"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="Timeline JSON files, .gpx/.tcx tracks, .csv logs")
    ap.add_argument("--country", choices=["us", "uk"], required=True)
    ap.add_argument("--calendar", action="append", default=[], help=".ics of work appointments (repeatable)")
    ap.add_argument("--business-place", action="append", default=[],
                    help="client or site: a name as Timeline shows it, or '[Label=]lat,lon' (matched within 300 m)")
    ap.add_argument("--home", help="lat,lon of home if Timeline doesn't label it")
    ap.add_argument("--work", help="lat,lon of the regular workplace")
    ap.add_argument("--vehicle", choices=["car", "motorcycle", "bike"], default="car")
    ap.add_argument("--from", dest="start")
    ap.add_argument("--to", dest="end")
    ap.add_argument("--min-miles", type=float, default=0.5)
    ap.add_argument("--tz", help="time zone for sources that only record UTC (Takeout, GPX), e.g. America/Chicago")
    ap.add_argument("--out", default="mileage")
    a = ap.parse_args(argv)
    global LOCAL
    if a.tz:
        try:
            from zoneinfo import ZoneInfo
            LOCAL = ZoneInfo(a.tz)
        except Exception:
            sys.exit(f"unknown time zone {a.tz!r} (on Windows: pip install tzdata)")
    trips, kinds, problems = [], [], []
    for n, p in enumerate(a.inputs):
        try:
            t, kind = read_source(p)
        except (OSError, ValueError) as e:
            sys.exit(f"{p}: {e}")
        trips += [dict(x, file_no=n) for x in t]
        kinds.append((os.path.basename(p), kind, len(t)))
    home = parse_point(a.home) if a.home else None
    work = parse_point(a.work) if a.work else None
    start = date.fromisoformat(a.start) if a.start else None
    end = date.fromisoformat(a.end) if a.end else None
    events = defaultdict(list)  # UTC day -> appointments starting or ending that day
    horizon = end or max((local(t["start"]).date() for t in trips), default=None)
    for c in a.calendar:
        for ev in read_ics(c, horizon, LOCAL, problems):
            for d in {ev[0].astimezone(timezone.utc).date(), ev[1].astimezone(timezone.utc).date()}:
                events[d].append(ev)
    wanted_modes = {"CYCLING", "ON_BICYCLE"} if a.vehicle == "bike" else DRIVE | {"MOTORCYCLING"}
    skipped_modes = defaultdict(float)
    rows, dupes = [], 0
    for t in sorted(trips, key=lambda x: x["start"]):
        d = t.get("day") or local(t["start"]).date()
        if (start and d < start) or (end and d > end):
            continue
        mode = t["mode"].split(" ")[0]
        if t["mode"] not in ("TRACK", "LOGGED") and mode not in wanted_modes:
            skipped_modes[t["mode"]] += t["km"] / KM_PER_MI
            continue
        miles = t["km"] / KM_PER_MI
        if miles < a.min_miles:
            continue
        if any(r["t"]["file_no"] != t["file_no"] and abs((r["t"]["start"] - t["start"]).total_seconds()) <= 120
               and abs((r["t"]["end"] - t["end"]).total_seconds()) <= 120 and abs(r["raw"] - miles) <= 0.05 * max(r["raw"], miles)
               for r in rows[-20:]):  # the same trip from two files (phone and dashcam): keep the first
            dupes += 1
            continue
        cat, purpose, why = classify(t, a, events, home, work)
        rows.append({"date": d, "t": t, "raw": miles, "miles": round(miles, 1), "cat": cat, "purpose": purpose, "why": why})
    # rates
    used_uk = defaultdict(float)
    out_rows, totals = [], defaultdict(lambda: defaultdict(float))
    for r in rows:
        d, miles = r["date"], r["miles"]
        rate_txt, amount = "", 0.0
        ty = uk_tax_year(d) if a.country == "uk" else str(d.year)
        if r["cat"] == "business":
            if a.country == "us":
                rate = irs_rate(d)
                if a.vehicle == "bike" or rate is None:
                    rate_txt = "n/a"
                    if rate is None:
                        problems.append(f"{d}: no IRS rate on file for that date")
                else:
                    amount = round(miles * rate / 100, 2)
                    rate_txt = f"{rate}c"
                    if d > IRS_LATEST:
                        problems.append(f"{d}: after the last IRS rate on file ({IRS_LATEST}); check irs.gov")
            else:
                hi, lo = HMRC[a.vehicle]
                first = max(0.0, min(miles, 10000 - used_uk[ty]))
                amount = round((first * hi + (miles - first) * lo) / 100, 2)
                used_uk[ty] = round(used_uk[ty] + miles, 1)
                rate_txt = f"{hi}p" if first == miles else (f"{lo}p" if first == 0 else f"{hi}p/{lo}p")
        totals[ty][r["cat"] + "_miles"] += miles
        totals[ty]["amount"] = round(totals[ty]["amount"] + amount, 2)  # the CSV's amounts add up to the report's
        totals[ty][r["cat"] + "_trips"] += 1
        if r["cat"] == "business" and not r["purpose"]:
            totals[ty]["no_purpose"] += 1
        t = r["t"]
        out_rows.append([d.isoformat(), local(t["start"]).strftime("%H:%M") if t["mode"] != "LOGGED" else t["start"].strftime("%H:%M"),
                         local(t["end"]).strftime("%H:%M") if t["mode"] != "LOGGED" else t["end"].strftime("%H:%M") if t["end"] != t["start"] else "",
                         t.get("from", ""), t.get("to", ""), miles, round(t["km"], 1), r["cat"], r["purpose"], rate_txt, f"{amount:.2f}" if amount else "",
                         r["why"], t["source"] + (" (distance estimated)" if t.get("estimated") else "")])
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "mileage-log.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "start", "end", "from", "to", "miles", "km", "category", "business_purpose", "rate",
                    "amount_" + ("usd" if a.country == "us" else "gbp"), "why_this_category", "source"])
        w.writerows(out_rows)
    cur = "$" if a.country == "us" else "£"
    label = "Tax year (6 Apr to 5 Apr)" if a.country == "uk" else "Year"
    rep = ["# Mileage log report", "",
           f"{len(out_rows)} trips in the log from {len(a.inputs)} file(s); "
           + ("IRS standard mileage rate" if a.country == "us" else f"HMRC approved mileage rates for a {a.vehicle}") + ".", "",
           f"| {label} | Business miles | Claim | Commute miles | Personal miles | Review miles | Business trips without a purpose |",
           "|---|---|---|---|---|---|---|"]
    for ty in sorted(totals):
        tt = totals[ty]
        rep.append(f"| {ty} | {tt['business_miles']:,.1f} | {cur}{tt['amount']:,.2f} | {tt['commute_miles']:,.1f} | "
                   f"{tt['personal_miles']:,.1f} | {tt['review_miles']:,.1f} | {int(tt['no_purpose'])} |")
    rep += ["", "| File | Read as | Trips |", "|---|---|---|"] + [f"| {f} | {k} | {n} |" for f, k, n in kinds]
    if skipped_modes:
        rep += ["", "Left out (not driving" + (", or not cycling" if a.vehicle == "bike" else "") + "): "
                + ", ".join(f"{m.lower().replace('_', ' ')} {mi:,.1f} mi" for m, mi in sorted(skipped_modes.items()))
                + (". Taxi rides aren't your own vehicle: claim the fare as an expense instead." if "IN_TAXI" in skipped_modes else "")]
    if dupes:
        rep += ["", f"{dupes} trip(s) appeared in two files (start and end within 2 minutes, distance within 5%) and were counted once."]
    review = sum(1 for r in rows if r["cat"] == "review")
    rep += ["", "## Before using it", "",
            f"- {review} trips are marked **review**: set `category` to business or personal and add a purpose." if review else
            "- Every trip has a category.",
            "- Every business trip needs a business purpose in the log (who or what the trip was for)."]
    if a.country == "us":
        rep += ["- The IRS expects a record made at or near the time of each trip: date, miles, destination and business "
                "purpose (Publication 463). A log rebuilt from Timeline is strongest when kept with the calendar it was matched to.",
                "- Commuting between home and a regular workplace isn't deductible. The rate replaces actual car costs; "
                "parking and tolls for business trips can be added separately."]
    else:
        rep += ["- HMRC's rates apply per tax year: the higher rate for the first 10,000 business miles, the lower after. "
                "If an employer pays less than the approved amount, the difference can be claimed as Mileage Allowance Relief.",
                "- Ordinary commuting to a permanent workplace isn't business travel."]
    rep += [f"- {p}" for p in sorted(set(problems))]
    if not a.tz and (any(not x[0].utcoffset() for evs in events.values() for x in evs) or any(
            not r["t"]["start"].utcoffset() and r["t"]["mode"] != "LOGGED" for r in rows)):
        rep.append("- Times from UTC-only sources (Takeout, GPX, calendar times ending in Z) are shown in this computer's time zone; "
                   "rerun with `--tz` (where you drove) if that's different.")
    if any(r["t"].get("estimated") for r in rows):
        rep.append("- Some distances are estimates (no route distance in the source); they're marked in the `source` column.")
    rep += ["", "This is a calculation aid, not tax advice."]
    open(os.path.join(a.out, "mileage-report.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    bm = sum(tt["business_miles"] for tt in totals.values())
    amt = sum(tt["amount"] for tt in totals.values())
    print(f"{len(out_rows)} trips: {bm:,.1f} business miles, claim {cur}{amt:,.2f}; {review} to review -> {a.out}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
