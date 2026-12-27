#!/usr/bin/env python3
"""Convert, merge, split, trim and fix workout files: GPX, FIT, TCX, KML and CSV, and Strava bulk-export zips.

    python3 workout.py ride.fit --to gpx                               # FIT -> GPX (heart rate, cadence, power kept)
    python3 workout.py part1.gpx part2.fit --merge --to gpx --out ride.gpx   # one ride from two files
    python3 workout.py run.gpx --hide-ends 300 --to gpx                # privacy: hide 300 m around start and finish
    python3 workout.py export_12345.zip --to gpx --out strava-gpx/     # a Strava bulk export, one GPX per activity
    python3 workout.py run.tcx --stats                                 # distance, times, pace, climb, heart rate

Writes GPX 1.1, TCX, CSV or GeoJSON and a report (<output>-report.md) that re-reads the output and checks that
points, times, heart rate, cadence and power came through. Exit code: 0 done, 1 something didn't carry over,
3 nothing readable. Standard library only.
"""
import argparse, os, re, sys
from datetime import timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ops
import readers
import writers
from workout_report import report, stats_lines

EXT = {"gpx": ".gpx", "tcx": ".tcx", "csv": ".csv", "geojson": ".geojson"}


def when(text, act, end=False):
    """An ISO time, or an offset from the start ('+5m', '+90s') or from the end ('-2m')."""
    m = re.fullmatch(r"([+-])(\d+(?:\.\d+)?)([smh]?)", text.strip())
    if m:
        st = ops.stats(act)
        base = st["end"] if m.group(1) == "-" else st["start"]
        if base is None:
            sys.exit("--trim needs times in the file")
        secs = float(m.group(2)) * {"": 1, "s": 1, "m": 60, "h": 3600}[m.group(3)]
        return base + timedelta(seconds=-secs if m.group(1) == "-" else secs)
    t = readers.parse_time(text)
    if t is None:
        sys.exit(f"can't read the time {text!r}: use 2026-05-01T07:30:00Z, +5m or -2m")
    return t


def render(acts, fmt):
    for a in acts:
        ops.with_distance(a)
    if fmt == "gpx":
        return writers.gpx(acts)
    if fmt == "tcx":
        return writers.tcx(acts, ops.stats)
    if fmt == "csv":
        return writers.table(acts)
    return writers.geojson(acts)


def safe(name):
    return re.sub(r"[^\w\-. ]+", "_", name).strip(" .")[:80] or "activity"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help=".gpx .fit .tcx .kml .csv, .gz of those, or a .zip (Strava export)")
    ap.add_argument("--to", choices=sorted(EXT), default="gpx")
    ap.add_argument("--out", help="output file, or a folder when there are several activities")
    ap.add_argument("--merge", action="store_true", help="join all inputs into one activity, in time order")
    ap.add_argument("--split-gap", type=float, metavar="MIN", help="start a new segment after a pause this long")
    ap.add_argument("--split-files", action="store_true", help="with --split-gap: one file per part")
    ap.add_argument("--trim-start", help="drop points before this time (ISO time, or +5m from the start)")
    ap.add_argument("--trim-end", help="drop points after this time (ISO time, or -2m from the end)")
    ap.add_argument("--hide-ends", type=float, metavar="M", help="drop points within M metres of start and finish")
    ap.add_argument("--hide-near", action="append", default=[], metavar="LAT,LON,M",
                    help="drop points within M metres of a place (repeatable)")
    ap.add_argument("--shift", type=float, metavar="SECONDS", help="move every time by this many seconds")
    ap.add_argument("--start", help="move the times so the activity starts at this ISO time")
    ap.add_argument("--simplify", type=float, metavar="M", help="fewer points, keeping the shape within M metres")
    ap.add_argument("--name", help="activity name in the output")
    ap.add_argument("--sport", help="sport in the output (running, cycling, walking, hiking...)")
    ap.add_argument("--stats", action="store_true", help="only print the numbers; write no file")
    argv = list(sys.argv[1:] if argv is None else argv)
    for i, x in enumerate(argv[:-1]):  # let '--trim-end -2m' through argparse, which reads -2m as an option
        if x in ("--trim-start", "--trim-end", "--shift") and re.fullmatch(r"-\d+(\.\d+)?[smh]?", argv[i + 1]):
            argv[i:i + 2] = [f"{x}={argv[i + 1]}"]
    args = ap.parse_args(argv)

    acts, notes = [], []
    for path in args.inputs:
        if not os.path.exists(path):
            sys.exit(f"{path}: file not found")
        try:
            found = readers.read_bytes(open(path, "rb").read(), path)
        except Exception as e:  # one bad file shouldn't stop the rest
            notes.append(f"{os.path.basename(path)}: couldn't read it ({type(e).__name__}: {e})")
            continue
        if not found:
            notes.append(f"{os.path.basename(path)}: no track points in it")
        acts += [a for a in found if a["segments"]]
        notes += [f"{a['source']}: {n}" for a in found for n in a["notes"]]
    if not acts:
        print("\n".join(notes) or "Nothing readable in the input.", file=sys.stderr)
        return 3
    before = {id(a): ops.stats(a) for a in acts}
    done = []
    if args.merge and len(acts) > 1:
        clash = ops.overlaps(acts)
        if clash:
            notes += [f"{x} and {y} overlap in time: merged anyway (check it's one activity recorded twice)" for x, y in clash]
        n = len(acts)
        acts = [ops.merge(acts)]
        done.append(f"merged {n} files into one activity (each kept as its own segment, so the gap isn't drawn as a line)")
    for a in acts:
        a["before"] = ops.stats(a) if args.merge else before[id(a)]
        n0 = a["before"]["points"]
        a["name"] = args.name or a["name"]
        a["sport"] = args.sport or a["sport"]
        if args.trim_start or args.trim_end:
            ops.trim(a, when(args.trim_start, a) if args.trim_start else None,
                     when(args.trim_end, a, True) if args.trim_end else None)
            done.append(f"{a['name']}: trimmed, {n0 - len(ops.points(a))} points dropped")
        for spec in args.hide_near:
            lat, lon, m = [float(x) for x in spec.split(",")]
            d, passes, near = ops.hide_near(a, lat, lon, m)
            done.append(f"{a['name']}: {d} points within {m:g} m of a hidden place dropped ({passes} separate "
                        f"pass{'es' if passes != 1 else ''}, each cut so no line crosses the zone); the nearest point left is "
                        + (f"{near:.0f} m away" if near is not None else "none"))
        if args.hide_ends:
            d, passes = ops.hide_ends(a, args.hide_ends)
            done.append(f"{a['name']}: {d} points within {args.hide_ends:g} m of start and finish dropped"
                        + (f" (the track passed through {passes} times; each pass cut)" if passes > 2 else ""))
        if args.start or args.shift:
            st = ops.stats(a)["start"]
            if args.start and not re.search(r"(Z|[+-]\d{2}:?\d{2})$", args.start.strip()):
                sys.exit(f"--start {args.start}: say which time zone, e.g. {args.start}Z for UTC or {args.start}+02:00 "
                         "for Paris in summer (apps show local time). Or use --shift with the hours to move.")
            secs = args.shift or ((readers.parse_time(args.start) - st).total_seconds() if st else 0)
            ops.shift(a, secs)
            done.append(f"{a['name']}: times moved by {secs:+.0f} s")
        if args.split_gap:
            a["segments"] = ops.split_gaps(a, args.split_gap)
            done.append(f"{a['name']}: {len(a['segments'])} segment(s) after splitting at pauses over {args.split_gap:g} min")
        if args.simplify:
            k = len(ops.points(a))
            a["segments"] = [ops.simplify(s, args.simplify) for s in a["segments"]]
            done.append(f"{a['name']}: simplified from {k} to {len(ops.points(a))} points (within {args.simplify:g} m)")
    if args.split_files and args.split_gap:
        acts = [dict(a, name=f"{a['name']} part {i}", segments=[s]) for a in acts for i, s in enumerate(a["segments"], 1)]
        for a in acts:
            a["before"] = ops.stats(a)

    for a in acts:  # each activity in a format that can hold it: no GPS -> TCX, no times -> GPX
        st = ops.stats(a)
        a["fmt"] = args.to
        if args.to in ("gpx", "geojson") and not st["located"] and st["with"]["t"]:
            a["fmt"] = "tcx"
            notes.append(f"{a['name']} ({a['source']}): no GPS positions (indoor, treadmill or trainer), so it was "
                         f"written as TCX, which keeps its times, heart rate, cadence and power")
        elif args.to == "tcx" and not st["with"]["t"] and st["located"]:
            a["fmt"] = "gpx"
            notes.append(f"{a['name']} ({a['source']}): no times on its points (a planned route?), so it was written "
                         "as GPX; TCX needs times")
    skipped = [a for a in acts if (a["fmt"] in ("gpx", "geojson") and not ops.stats(a)["located"])
               or (a["fmt"] == "tcx" and not ops.stats(a)["with"]["t"])]
    notes += [f"{a['name']} ({a['source']}): neither positions nor times, nothing to write" for a in skipped]
    acts = [a for a in acts if a not in skipped]
    if not acts:
        print("\n".join(notes), file=sys.stderr)
        return 3
    if args.stats:
        print("\n".join(stats_lines(acts) + [f"- {n}" for n in notes]))
        return 0
    paths = targets(acts, args)
    for a, path in zip(acts, paths):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(render([a], a["fmt"]))
    text, problems = report(acts, paths, args, done, notes, readers, ops)
    base = os.path.splitext(args.out)[0] if args.out and len(paths) == 1 else os.path.join(os.path.dirname(paths[0]), "workouts")
    with open(base + "-report.md", "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    return 1 if problems else 0


def targets(acts, args):
    if len(acts) == 1 and args.out and not args.out.endswith(("/", os.sep)) and not os.path.isdir(args.out):
        return [os.path.splitext(args.out)[0] + EXT[acts[0].get("fmt", args.to)]]
    folder = args.out or os.path.dirname(os.path.abspath(args.inputs[0]))
    names, out = set(), []
    for a in acts:
        st = ops.stats(a)["start"]
        stem = safe((st.strftime("%Y-%m-%d ") if st else "") + (a["name"] or "activity"))
        n, cand = 1, stem
        while cand.lower() in names:
            n += 1
            cand = f"{stem} ({n})"
        names.add(cand.lower())
        out.append(os.path.join(folder, cand + EXT[a.get("fmt", args.to)]))
    return out


if __name__ == "__main__":
    sys.exit(main())
