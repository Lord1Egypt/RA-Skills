#!/usr/bin/env python3
"""Convert an Apple Health export into spreadsheets: one row per day (steps, distance, energy, heart rate, HRV,
sleep by stage, weight...), one row per workout, monthly averages, and each workout's route as a GPX file.
Steps, distance, flights and energy are de-duplicated between iPhone and Apple Watch the way the Health app does:
where two devices overlap in time, the higher-priority one counts.

    python health_export.py export.zip --out health/
    python health_export.py export.zip --out health/ --from 2025-01-01 --to 2025-12-31 --units imperial
    python health_export.py export.zip --out health/ --raw HeartRate --raw BodyMass --prefer "Garmin Connect"

Writes daily.csv, workouts.csv, monthly.csv, routes/*.gpx, raw-<Type>.csv (for --raw) and health-report.md.
Standard library only; nothing is uploaded.
"""
import argparse
import csv
import os
import re
import sys
from collections import defaultdict
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from health_read import Export, iter_health  # noqa: E402

ADDITIVE = {"StepCount": "steps", "DistanceWalkingRunning": "distance", "FlightsClimbed": "flights",
            "ActiveEnergyBurned": "active_energy", "BasalEnergyBurned": "basal_energy", "AppleExerciseTime": "exercise_min",
            "DistanceCycling": "cycling_distance"}
AVERAGED = {"HeartRate": "hr", "RestingHeartRate": "resting_hr", "HeartRateVariabilitySDNN": "hrv_ms",
            "OxygenSaturation": "spo2", "RespiratoryRate": "resp_rate", "VO2Max": "vo2max", "WalkingHeartRateAverage": "walking_hr"}
LAST = {"BodyMass": "weight", "BodyFatPercentage": "body_fat", "BodyMassIndex": "bmi"}
ASLEEP = {"HKCategoryValueSleepAnalysisAsleep", "HKCategoryValueSleepAnalysisAsleepUnspecified",
          "HKCategoryValueSleepAnalysisAsleepCore", "HKCategoryValueSleepAnalysisAsleepDeep", "HKCategoryValueSleepAnalysisAsleepREM"}
STAGE = {"HKCategoryValueSleepAnalysisAsleepCore": "core", "HKCategoryValueSleepAnalysisAsleepDeep": "deep",
         "HKCategoryValueSleepAnalysisAsleepREM": "rem", "HKCategoryValueSleepAnalysisAwake": "awake",
         "HKCategoryValueSleepAnalysisInBed": "in_bed"}
TO_KM = {"km": 1, "m": 0.001, "mi": 1.609344, "ft": 0.0003048, "yd": 0.0009144, "cm": 0.00001}
TO_KCAL = {"kcal": 1, "Cal": 1, "kJ": 1 / 4.184, "cal": 0.001}
TO_KG = {"kg": 1, "lb": 0.45359237, "g": 0.001, "st": 6.35029318}


def priority(sources, prefer):
    def rank(s):
        for i, p in enumerate(prefer):
            if p.lower() in s.lower():
                return (0, i, s)
        if "watch" in s.lower():
            return (1, 0, s)
        if "iphone" in s.lower() or "phone" in s.lower():
            return (2, 0, s)
        return (3, 0, s)
    return sorted(sources, key=rank)


def merge_intervals(iv):
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def uncovered(a, b, cov):
    """Seconds of [a, b] not inside the merged intervals cov."""
    left = b - a
    for x, y in cov:
        lo, hi = max(a, x), min(b, y)
        if hi > lo:
            left -= hi - lo
    return max(left, 0.0)


def dedupe(records, prefer):
    """records: [(source, start_ts, end_ts, value)] of one quantity on one day -> (total, per_source dict)."""
    by_src = defaultdict(list)
    for r in records:
        by_src[r[0]].append(r)
    total, cov, per = 0.0, [], {}
    for src in priority(by_src, prefer):
        rs = by_src[src]
        per[src] = sum(r[3] for r in rs)
        for s, a, b, v in rs:
            if b <= a:  # instantaneous sample: count it if no better source covers that moment
                if not any(x <= a <= y for x, y in cov):
                    total += v
                continue
            total += v * uncovered(a, b, cov) / (b - a)
        cov = merge_intervals([list(c) for c in cov] + [[r[1], r[2]] for r in rs if r[2] > r[1]])
    return total, per


def convert(v, unit, table):
    f = table.get(unit)
    return v * f if (v is not None and f is not None) else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export", help="export.zip, export.xml or the unzipped apple_health_export folder")
    ap.add_argument("--out", default="health-export")
    ap.add_argument("--from", dest="start")
    ap.add_argument("--to", dest="end")
    ap.add_argument("--units", choices=["metric", "imperial"], default="metric")
    ap.add_argument("--prefer", action="append", default=[], help="source to trust first (repeatable), e.g. 'Garmin'")
    ap.add_argument("--raw", action="append", default=[], help="also export every sample of a type, e.g. HeartRate")
    ap.add_argument("--no-routes", action="store_true")
    a = ap.parse_args(argv)
    try:
        ex = Export(a.export)
    except (OSError, ValueError) as e:
        sys.exit(f"{a.export}: {e}")
    start = date.fromisoformat(a.start) if a.start else None
    end = date.fromisoformat(a.end) if a.end else None
    add = defaultdict(lambda: defaultdict(list))   # day -> field -> [(src, s, e, value)]
    avg = defaultdict(lambda: defaultdict(list))   # day -> field -> [values]
    last = defaultdict(dict)                       # day -> field -> (time, value)
    sleep = defaultdict(lambda: defaultdict(list))  # wake day -> stage -> [(src, s, e, 1)]
    workouts, activity, sources, raw_out, counts = [], {}, defaultdict(int), {}, defaultdict(int)
    os.makedirs(a.out, exist_ok=True)
    raw_want = {r.lower(): r for r in a.raw}
    try:
        for kind, it in iter_health(ex, start, end):
            if kind == "activity":
                activity[it["dateComponents"]] = it
                continue
            if kind == "workout":
                workouts.append(it)
                continue
            t, d = it["type"], it["start"].date()
            counts[t] += 1
            sources[it["source"]] += 1
            if t.lower() in raw_want:
                w = raw_out.get(t)
                if w is None:
                    f = open(os.path.join(a.out, f"raw-{t}.csv"), "w", encoding="utf-8-sig", newline="")
                    w = raw_out[t] = (f, csv.writer(f))
                    w[1].writerow(["start", "end", "value", "unit", "source"])
                w[1].writerow([it["start"].isoformat(), it["end"].isoformat(), it["value"], it["unit"], it["source"]])
            if t in ADDITIVE and it["num"] is not None:
                v = it["num"]
                if t.startswith("Distance"):
                    v = convert(v, it["unit"], TO_KM)
                elif t.endswith("EnergyBurned"):
                    v = convert(v, it["unit"], TO_KCAL)
                if v is not None:
                    add[d][ADDITIVE[t]].append((it["source"], it["start"].timestamp(), it["end"].timestamp(), v))
            elif t in AVERAGED and it["num"] is not None:
                v = it["num"] * (100 if t == "OxygenSaturation" and it["num"] <= 1 else 1)
                avg[d][AVERAGED[t]].append(v)
            elif t in LAST and it["num"] is not None:
                v = convert(it["num"], it["unit"], TO_KG) if t == "BodyMass" else it["num"] * (100 if t == "BodyFatPercentage" and it["num"] <= 1 else 1)
                if v is not None and (LAST[t] not in last[d] or it["start"] >= last[d][LAST[t]][0]):
                    last[d][LAST[t]] = (it["start"], v)
            elif t == "SleepAnalysis":
                stage = "asleep" if it["value"] in ASLEEP else STAGE.get(it["value"])
                if stage:
                    rec = (it["source"], it["start"].timestamp(), it["end"].timestamp(), 1.0)
                    wake = it["end"].date()
                    sleep[wake][stage].append(rec)
                    if it["value"] in STAGE and STAGE[it["value"]] in ("core", "deep", "rem"):
                        sleep[wake][STAGE[it["value"]]].append(rec)
    except Exception as e:  # truncated or damaged XML: keep what was read
        problems = [f"the export stopped being readable part way ({e.__class__.__name__}: {e}); results cover what came before"]
    else:
        problems = []
    for f, _ in raw_out.values():
        f.close()

    imperial = a.units == "imperial"
    dist_u, dist_f = ("mi", 1 / 1.609344) if imperial else ("km", 1)
    wt_u, wt_f = ("lb", 1 / 0.45359237) if imperial else ("kg", 1)
    days = sorted(set(add) | set(avg) | set(last) | set(sleep) | {date.fromisoformat(k) for k in activity} |
                  {w["start"].date() for w in workouts})
    if start:
        days = [d for d in days if d >= start]
    if end:
        days = [d for d in days if d <= end]
    wk_by_day = defaultdict(int)
    for w in workouts:
        wk_by_day[w["start"].date()] += 1
    cols = ["date", "steps", f"distance_{dist_u}", "flights", "active_kcal", "resting_kcal", "exercise_min", "stand_hours",
            "resting_hr", "avg_hr", "min_hr", "max_hr", "walking_hr", "hrv_ms", "spo2_pct", "resp_rate", "vo2max",
            f"weight_{wt_u}", "body_fat_pct", "sleep_h", "sleep_core_h", "sleep_deep_h", "sleep_rem_h", "awake_h", "in_bed_h", "workouts"]
    rows, raw_steps, dd_steps, per_src_steps = [], 0.0, 0.0, defaultdict(float)
    for d in days:
        r = {c: "" for c in cols}
        r["date"] = d.isoformat()
        for fld, recs in add[d].items():
            tot, per = dedupe(recs, a.prefer)
            if fld == "steps":
                raw_steps += sum(per.values())
                dd_steps += tot
                for s, v in per.items():
                    per_src_steps[s] += v
            key = {"steps": "steps", "distance": f"distance_{dist_u}", "flights": "flights", "active_energy": "active_kcal",
                   "basal_energy": "resting_kcal", "exercise_min": "exercise_min"}.get(fld)
            if key:
                val = tot * dist_f if fld == "distance" else tot
                r[key] = round(val) if fld in ("steps", "flights", "active_energy", "basal_energy", "exercise_min") else round(val, 2)
        hr = avg[d].get("hr", [])
        if hr:
            r.update(avg_hr=round(sum(hr) / len(hr)), min_hr=round(min(hr)), max_hr=round(max(hr)))
        for fld, col, nd in (("resting_hr", "resting_hr", 0), ("walking_hr", "walking_hr", 0), ("hrv_ms", "hrv_ms", 1),
                             ("spo2", "spo2_pct", 1), ("resp_rate", "resp_rate", 1), ("vo2max", "vo2max", 1)):
            v = avg[d].get(fld)
            if v:
                r[col] = round(sum(v) / len(v), nd) if nd else round(sum(v) / len(v))
        if "weight" in last[d]:
            r[f"weight_{wt_u}"] = round(last[d]["weight"][1] * wt_f, 1)
        if "body_fat" in last[d]:
            r["body_fat_pct"] = round(last[d]["body_fat"][1], 1)
        for stage, col in (("asleep", "sleep_h"), ("core", "sleep_core_h"), ("deep", "sleep_deep_h"), ("rem", "sleep_rem_h"),
                           ("awake", "awake_h"), ("in_bed", "in_bed_h")):
            recs = sleep[d].get(stage)
            if recs:
                secs = sum(b - x for x, b in merge_intervals([[s, e] for _, s, e, _ in
                                                               [x for x in recs if x[0] == priority({y[0] for y in recs}, a.prefer)[0]]]))
                r[col] = round(secs / 3600, 2)
        act = activity.get(d.isoformat())
        if act:
            if not r["exercise_min"] and act.get("appleExerciseTime"):
                r["exercise_min"] = round(float(act["appleExerciseTime"]))
            if act.get("appleStandHours"):
                r["stand_hours"] = round(float(act["appleStandHours"]))
        r["workouts"] = wk_by_day.get(d, "") or ""
        rows.append(r)
    with open(os.path.join(a.out, "daily.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    # workouts and routes
    wcols = ["start", "end", "type", "duration_min", f"distance_{dist_u}", "energy_kcal", "avg_hr", "max_hr", "source", "route_gpx"]
    wrows, routes_saved, routes_missing = [], 0, 0
    for wk in sorted(workouts, key=lambda x: x["start"]):
        dur = wk["duration"]
        if dur is not None and wk["duration_unit"] in ("s", "sec"):
            dur /= 60
        elif dur is not None and wk["duration_unit"] in ("hr", "h"):
            dur *= 60
        if dur is None:
            dur = (wk["end"] - wk["start"]).total_seconds() / 60
        dist = convert(wk["distance"], wk["distance_unit"], TO_KM)
        en = convert(wk["energy"], wk["energy_unit"], TO_KCAL)
        for key, s in wk["stats"].items():
            if dist is None and key.startswith("Distance") and s.get("sum") is not None:
                dist = convert(s["sum"], s["unit"], TO_KM)
            if en is None and key == "ActiveEnergyBurned" and s.get("sum") is not None:
                en = convert(s["sum"], s["unit"], TO_KCAL)
        hrs = wk["stats"].get("HeartRate", {})
        gpx_name = ""
        if wk["routes"] and not a.no_routes:
            data = ex.route(wk["routes"][0])
            if data:
                os.makedirs(os.path.join(a.out, "routes"), exist_ok=True)
                gpx_name = f"routes/{wk['start']:%Y-%m-%d_%H%M} {re.sub(r'[^A-Za-z0-9]+', ' ', wk['type']).strip()}.gpx"
                open(os.path.join(a.out, gpx_name), "wb").write(data)
                routes_saved += 1
            else:
                routes_missing += 1
        wrows.append([wk["start"].isoformat(sep=" "), wk["end"].isoformat(sep=" "), re.sub(r"(?<!^)(?=[A-Z])", " ", wk["type"]),
                      round(dur, 1), round(dist * dist_f, 2) if dist is not None else "", round(en) if en is not None else "",
                      round(hrs["average"]) if hrs.get("average") else "", round(hrs["maximum"]) if hrs.get("maximum") else "",
                      wk["source"], gpx_name])
    with open(os.path.join(a.out, "workouts.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(wcols)
        w.writerows(wrows)

    # monthly
    mon = defaultdict(lambda: defaultdict(list))
    for r in rows:
        m = r["date"][:7]
        for c in ("steps", f"distance_{dist_u}", "active_kcal", "exercise_min", "resting_hr", "hrv_ms", "sleep_h", f"weight_{wt_u}"):
            if r[c] != "":
                mon[m][c].append(float(r[c]))
        mon[m]["workouts"].append(float(r["workouts"] or 0))
        mon[m]["days"].append(1)
    mcols = ["month", "days_with_data", "avg_steps", f"total_distance_{dist_u}", "avg_active_kcal", "avg_exercise_min",
             "avg_resting_hr", "avg_hrv_ms", "avg_sleep_h", f"avg_weight_{wt_u}", "workouts"]
    with open(os.path.join(a.out, "monthly.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(mcols)
        for m in sorted(mon):
            g = mon[m]
            av = lambda c, nd=0: (round(sum(g[c]) / len(g[c]), nd) if nd else round(sum(g[c]) / len(g[c]))) if g.get(c) else ""  # noqa: E731
            w.writerow([m, len(g["days"]), av("steps"), round(sum(g[f"distance_{dist_u}"]), 1) if g.get(f"distance_{dist_u}") else "",
                        av("active_kcal"), av("exercise_min"), av("resting_hr"), av("hrv_ms", 1), av("sleep_h", 2),
                        av(f"weight_{wt_u}", 1), int(sum(g["workouts"]))])

    # report
    rep = ["# Apple Health export report", "",
           f"- {len(rows)} days ({rows[0]['date'] if rows else '-'} to {rows[-1]['date'] if rows else '-'}), "
           f"{sum(counts.values()):,} samples, {len(workouts)} workouts, {routes_saved} routes saved"
           + (f" ({routes_missing} route files missing from the export)" if routes_missing else "") + ".",
           f"- Units: {'miles, pounds' if imperial else 'kilometres, kilograms'}; energy in kcal; times as recorded on the phone."]
    if raw_steps:
        rep.append(f"- Steps: {round(raw_steps):,} counted by all devices together; {round(dd_steps):,} after removing overlap "
                   f"(order of trust: {', '.join(priority(per_src_steps, a.prefer))}).")
    rep += ["", "## Sources", "", "| Source | Samples |", "|---|---|"] + [f"| {s} | {n:,} |" for s, n in sorted(sources.items(), key=lambda x: -x[1])[:20]]
    rep += ["", "## Most common data types", "", "| Type | Samples |", "|---|---|"] + [f"| {t} | {n:,} |" for t, n in sorted(counts.items(), key=lambda x: -x[1])[:25]]
    if raw_out:
        rep += ["", "Raw samples written for: " + ", ".join(f"`raw-{t}.csv`" for t in raw_out)]
    missing_raw = [r for r in a.raw if r.lower() not in {t.lower() for t in raw_out}]
    if missing_raw:
        rep.append("No samples found for: " + ", ".join(missing_raw) + " (type names drop the HK prefix, e.g. HeartRate, BodyMass).")
    rep += ["", "Sleep is counted on the morning you wake up. Averages use every sample of the day. This is a data export, not medical advice."]
    rep += [f"- {p}" for p in problems]
    open(os.path.join(a.out, "health-report.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    print(f"{len(rows)} days, {len(workouts)} workouts, {routes_saved} routes -> {a.out}/")
    if problems:
        print(problems[0])
    return 0 if rows or workouts else 1


if __name__ == "__main__":
    sys.exit(main())
