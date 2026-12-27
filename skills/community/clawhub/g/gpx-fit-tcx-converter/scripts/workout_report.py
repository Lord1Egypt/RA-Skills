#!/usr/bin/env python3
"""The report workout.py writes: the numbers for each activity, what was changed, and a check that re-reads the
output files."""
import os
import ops


def hms(sec):
    sec = int(round(sec or 0))
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def pace(sec, metres, per):
    if not metres or not sec:
        return "-"
    p = sec / (metres / per)
    return f"{int(p // 60)}:{int(round(p % 60)):02d}"


FOOT = {"running", "walking", "hiking", "trail_running", "mountaineering", "snowshoeing", "cross_country_skiing"}
WHEELS = {"cycling", "e_biking", "mountain_biking", "gravel_cycling", "rowing", "paddling", "kayaking", "alpine_skiing"}


def stats_lines(acts):
    out = ["| Activity | Date | Sport | Distance | Elapsed | Moving | Pace /km | Pace /mi | Moving speed | Climb | Heart rate | Power |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for a in acts:
        s = ops.stats(a)
        km = s["distance"] / 1000
        out.append(" | ".join([
            f"| {a['name']}", s["start"].strftime("%Y-%m-%d %H:%M UTC") if s["start"] else "-", a["sport"] or "-",
            f"{km:.2f} km ({km / 1.609344:.2f} mi)" if s["distance"] else "- (no GPS or distance sensor)",
            hms(s["elapsed"]), hms(s["moving"]) if s["distance"] else "-",
            pace(s["moving"], s["distance"], 1000) if a["sport"] not in WHEELS else "-",
            pace(s["moving"], s["distance"], 1609.344) if a["sport"] not in WHEELS else "-",
            f"{s['distance'] / s['moving'] * 3.6:.1f} km/h ({s['distance'] / s['moving'] * 2.236936:.1f} mph)"
            if s["moving"] and s["distance"] and a["sport"] not in FOOT else "-",
            f"+{s['gain']:.0f} m / -{s['loss']:.0f} m" if s["ele_min"] is not None else "-",
            f"avg {s['hr_avg']:.0f}, max {s['hr_max']}" if s["hr_avg"] else "-",
            f"avg {s['power_avg']:.0f} W, max {s['power_max']} W" if s["power_avg"] is not None else "-"]) + " |")
    return out


def report(acts, paths, args, done, notes, readers, ops_):
    fmts = sorted({a.get("fmt", args.to).upper() for a in acts})
    out = ["# Workout files", "", f"{len(acts)} activit{'y' if len(acts) == 1 else 'ies'} written as {' and '.join(fmts)}: "
           + ", ".join(os.path.basename(p) for p in paths[:10]) + (f" and {len(paths) - 10} more" if len(paths) > 10 else "")
           + "."]
    unread = [n for n in notes if "couldn't read" in n or "nothing to write" in n]
    if unread:
        out.append(f"**{len(unread)} file(s) or activities couldn't be written; see Notes.**")
    out += ["", "## Numbers", ""] + stats_lines(acts)
    if done:
        out += ["", "## Changes", ""] + [f"- {d}" for d in done]
    out += ["", "## Check", ""]
    problems = []
    keeps = {"gpx": lambda p: p["lat"] is not None, "tcx": lambda p: p["t"] is not None}
    for a, path in zip(acts, paths):
        fmt = a.get("fmt", args.to)
        kept = keeps.get(fmt, lambda p: True)  # what each format can hold: GPX needs a position, TCX a time
        want = ops.stats(dict(a, segments=[s for s in ([p for p in seg if kept(p)] for seg in a["segments"]) if s]))
        try:
            back = readers.read_bytes(open(path, "rb").read(), path) if fmt != "geojson" else None
        except Exception as e:
            problems.append(f"{os.path.basename(path)} can't be read back ({type(e).__name__}: {e})")
            continue
        if back is None:
            continue
        got = ops.stats(back[0]) if back else None
        if not got:
            problems.append(f"{os.path.basename(path)}: no points when read back")
            continue
        exp_pts = want["points"]
        if got["points"] != exp_pts:
            problems.append(f"{os.path.basename(path)}: {got['points']} points read back, {exp_pts} expected")
        for k, label in (("hr", "heart rate"), ("cad", "cadence"), ("power", "power")):
            if got["with"][k] != want["with"][k]:
                problems.append(f"{os.path.basename(path)}: {label} on {got['with'][k]} points, {want['with'][k]} expected")
        if abs(got["distance"] - want["distance"]) > max(1.0, want["distance"] * 0.001):
            problems.append(f"{os.path.basename(path)}: distance {got['distance']:.0f} m read back, {want['distance']:.0f} m expected")
        if want["start"] and got["start"] != want["start"]:
            problems.append(f"{os.path.basename(path)}: start time changed")
        lost = ops.stats(a)["points"] - want["points"]
        if fmt == "gpx" and lost:
            notes.append(f"{a['name']}: {lost} point(s) without a position (indoor or no GPS fix) aren't in the GPX; "
                         "TCX and CSV keep them")
    if problems:
        out += [f"**{len(problems)} problem(s):**"] + [f"- {p}" for p in problems]
    else:
        out.append("Every output file was read back: points, times, distance, heart rate, cadence and power match.")
    for a in acts:
        s = ops.stats(a)
        if s["file_distance"] and s["distance"] and abs(s["file_distance"] - s["distance"]) > 0.03 * s["file_distance"]:
            notes.append(f"{a['name']}: the device recorded {s['file_distance'] / 1000:.2f} km but the GPS track measures "
                         f"{s['distance'] / 1000:.2f} km (wheel or foot sensors, or GPS drift; apps differ the same way)")
        back = sum(1 for seg in a["segments"] for x, y in zip(seg, seg[1:]) if x["t"] and y["t"] and y["t"] < x["t"])
        if back:
            notes.append(f"{a['name']}: the clock goes backwards {back} time(s); check the inputs aren't overlapping")
    if notes:
        out += ["", "## Notes", ""] + [f"- {n}" for n in notes]
    out += ["", f"How these are measured: distance follows the GPS points on a round Earth; moving time leaves out "
                f"time spent slower than {ops.MOVING * 3.6:.1f} km/h; climb ignores bumps under {ops.CLIMB:g} m. "
                "Strava and Garmin smooth the track their own ways, so their numbers can differ by a few percent."]
    return "\n".join(out) + "\n", problems
