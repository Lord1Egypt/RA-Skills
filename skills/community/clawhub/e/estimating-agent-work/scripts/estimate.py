#!/usr/bin/env python3
"""Estimate time for agent work from past stretches, and check estimates against actuals.

Standard library only. Reads the CSV files it is given, writes nothing, makes no network calls.

  python3 estimate.py range HISTORY.csv --kind new [--type build] [--elapsed 30] [--days 60]
  python3 estimate.py calibrate ESTIMATES.csv [--days 30]

Column layouts are described in references/calibration.md.
"""
import argparse
import csv
import statistics
import sys
from datetime import datetime, timedelta, timezone

ENOUGH = 6          # fewer comparables than this and the group widens
TAIL_SHARE = 0.25   # once fewer than a quarter of comparables are still running, it is the long tail
FACTOR_MIN_N = 10
FACTOR_BAND = (0.2, 4.0)
MIN_EST = 0.5       # estimates under half a minute are left out of every accuracy figure

HISTORY_COLS = {"kind"}
ESTIMATE_COLS = {"made_at", "estimate_minutes", "ended_at"}


class Problem(Exception):
    pass


def pct(values, p):
    values = sorted(values)
    if not values:
        return None
    return values[min(len(values) - 1, max(0, int(len(values) * p)))]


def num(text):
    try:
        return float(text) if text not in (None, "") else None
    except ValueError:
        return None


def when(text):
    """ISO date-time as aware UTC. Bare times are taken as UTC. None if blank or unreadable."""
    if not text or not text.strip():
        return None
    t = text.strip().replace("Z", "+00:00")
    try:
        d = datetime.fromisoformat(t)
    except ValueError:
        return None
    return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d.astimezone(timezone.utc)


def read_rows(path, needed):
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            cols = {(c or "").strip() for c in (reader.fieldnames or [])}
            missing = needed - cols
            if missing:
                raise Problem(f"{path} has no column named {', '.join(sorted(missing))}. Columns found: {', '.join(sorted(cols)) or 'none'}. See references/calibration.md.")
            return [{(k or "").strip(): v for k, v in row.items()} for row in reader]
    except FileNotFoundError:
        raise Problem(f"Can't find {path}.")
    except UnicodeDecodeError:
        raise Problem(f"{path} isn't UTF-8 text. Save it as CSV UTF-8 and try again.")


def fmt(m):
    if m is None:
        return "?"
    if m < 1:
        return f"{m * 60:.0f} s"
    if m < 60:
        return f"{m:.0f} min"
    return f"{m / 60:.1f} h"


def cmd_range(args):
    if args.elapsed is not None and args.elapsed < 0:
        raise Problem("--elapsed is minutes already run, so it can't be negative.")
    rows = read_rows(args.history, HISTORY_COLS)
    since = datetime.now(timezone.utc) - timedelta(days=args.days)
    durations, used_status, skipped, old = [], False, 0, 0
    for r in rows:
        if (r.get("kind") or "").strip() != args.kind:
            continue
        ended = when(r.get("ended"))
        if ended and ended < since:
            old += 1
            continue
        d = num(r.get("active_minutes"))
        if d is None:
            d = num(r.get("status_minutes"))
            used_status = used_status or d is not None
        if d is None or d < 0:
            skipped += 1
            continue
        durations.append((d, (r.get("type") or "").strip()))
    if skipped:
        print(f"Skipped {skipped} '{args.kind}' row(s) with no readable minutes.")
    if old:
        print(f"Left out {old} row(s) older than {args.days} days.")
    pool = [d for d, t in durations if args.type and t == args.type]
    on = f"{args.kind} / {args.type}"
    if len(pool) < ENOUGH:
        if args.type:
            print(f"Only {len(pool)} comparable(s) of type '{args.type}', so using every '{args.kind}' stretch. The range is wider.")
        pool = [d for d, _ in durations]
        on = args.kind
    if not pool:
        print("No comparables at all. Start from the defaults in the skill and log this stretch when it ends.")
        return 1
    if len(pool) < ENOUGH:
        print(f"Only {len(pool)} comparable(s) in all. Treat this as a rough first figure.")
    if used_status:
        print("Some rows had no active_minutes, so status time was used for them. Those run long.")
    if args.elapsed is not None:
        longer = [d for d in pool if d > args.elapsed]
        if not longer or len(longer) < len(pool) * TAIL_SHARE:
            share = int(100 * (1 - len(longer) / len(pool)))
            share = min(share, 99) if longer else share
            print(f"Already longer than {share}% of {len(pool)} comparable stretches ({on}). It is in the long tail. Say it is running long and what is holding it, instead of a new finish time.")
            return 0
        if len(longer) < ENOUGH:
            print(f"Only {len(longer)} comparable(s) ran this long. The range is rough.")
        pool = longer
    mid, lo, hi = pct(pool, 0.5), pct(pool, 0.25), pct(pool, 0.75)
    p10, p90 = pct(pool, 0.1), pct(pool, 0.9)
    print(f"Total for the stretch ({on}, {len(pool)} comparables): about {fmt(mid)}, usually {fmt(lo)} to {fmt(hi)}, rarely outside {fmt(p10)} to {fmt(p90)}.")
    if args.elapsed is not None:
        left = lambda x: fmt(max(0.0, x - args.elapsed))
        print(f"Time left from now: about {left(mid)}, usually {left(lo)} to {left(hi)}.")
    return 0


def summarise(pairs):
    ok = [p for p in pairs if p["est"] >= MIN_EST]
    if not ok:
        return None
    ratios = [p["actual"] / p["est"] for p in ok]
    ranged = [p for p in ok if p["low"] is not None and p["high"] is not None]
    out = {
        "n": len(ratios),
        "median": statistics.median(ratios),
        "within25": 100 * sum(0.75 <= r <= 1.25 for r in ratios) / len(ratios),
        "within50": 100 * sum(0.5 <= r <= 1.5 for r in ratios) / len(ratios),
        "early": 100 * sum(r < 1 for r in ratios) / len(ratios),
    }
    if ranged:
        out["in_range"] = 100 * sum(p["low"] <= p["actual"] <= p["high"] for p in ranged) / len(ranged)
        out["ranged"] = len(ranged)
    return out


def line(label, s):
    text = (f"{label} ({s['n']}): median actual/estimate {s['median']:.2f}, "
            f"within 25% {s['within25']:.0f}%, within 50% {s['within50']:.0f}%, finished early {s['early']:.0f}%")
    if "in_range" in s:
        text += f", inside the range given {s['in_range']:.0f}% of {s['ranged']}"
    return text + "."


def cmd_calibrate(args):
    rows = read_rows(args.estimates, ESTIMATE_COLS)
    since = datetime.now(timezone.utc) - timedelta(days=args.days)
    pairs, firsts, skipped, latest = [], {}, 0, None
    for r in rows:
        made, end, est = when(r.get("made_at")), when(r.get("ended_at")), num(r.get("estimate_minutes"))
        if end is None and (r.get("ended_at") or "").strip() == "":
            continue  # still running
        if not (made and end and est and est > 0) or end < made:
            skipped += 1
            continue
        latest = end if latest is None or end > latest else latest
        if end < since:
            continue
        p = {"actual": (end - made).total_seconds() / 60, "est": est, "low": num(r.get("low")), "high": num(r.get("high")),
             "source": (r.get("source") or "").strip().lower() or "unknown", "made": made}
        pairs.append(p)
        key = (r.get("task"), r.get("stretch_start"))
        if key not in firsts or made < firsts[key]["made"]:
            firsts[key] = p
    if skipped:
        print(f"Skipped {skipped} row(s) with an unreadable date or estimate. Dates must be ISO, such as 2025-01-14T09:50, and estimates above 0.")
    if not pairs:
        if latest:
            print(f"Nothing finished in the last {args.days} days. The latest finish in the log is {latest.date()}. Use --days to look further back.")
        else:
            print("No finished estimates in the log yet.")
        return 1
    first_list = list(firsts.values())
    for label, group in (("First estimates", first_list), ("All estimates", pairs)):
        s = summarise(group)
        print(line(label, s) if s else f"{label}: none usable (estimates under {MIN_EST} minutes are left out).")
    sources = sorted({p["source"] for p in first_list})
    if len(sources) > 1:
        for src in sources:
            s = summarise([p for p in first_list if p["source"] == src])
            if s:
                print("  " + line(f"First estimates from {src}", s))
    has_source = any(p["source"] != "unknown" for p in first_list)
    judged = [p for p in first_list if p["source"] in ("judgement", "judgment")] if has_source else first_list
    s = summarise(judged)
    which = "judgement" if has_source else "all"
    if not has_source:
        print("No source column, so the correction factor uses every first estimate. Add one to limit it to judgement figures.")
    if s and s["n"] >= FACTOR_MIN_N:
        factor = min(FACTOR_BAND[1], max(FACTOR_BAND[0], s["median"]))
        note = f" (clamped from {s['median']:.2f})" if factor != s["median"] else ""
        print(f"Correction factor: {factor:.2f}{note}. Multiply new judgement figures by this.")
    elif s:
        print(f"Correction factor: not yet ({s['n']} usable first estimates from {which}, needs {FACTOR_MIN_N}). Check figures against the base rate instead.")
    else:
        print(f"Correction factor: no usable first estimates from {which} in this window (estimates under {MIN_EST} minutes are left out).")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("range", help="middle and range for a new stretch from past stretches")
    r.add_argument("history")
    r.add_argument("--kind", required=True, choices=["new", "reply", "routine"])
    r.add_argument("--type", default="")
    r.add_argument("--elapsed", type=float, help="minutes this stretch has already run")
    r.add_argument("--days", type=int, default=60, help="only stretches that ended in this many days (rows with no date are kept)")
    c = sub.add_parser("calibrate", help="accuracy of past estimates and the correction factor")
    c.add_argument("estimates")
    c.add_argument("--days", type=int, default=30)
    args = ap.parse_args(argv)
    try:
        return cmd_range(args) if args.cmd == "range" else cmd_calibrate(args)
    except Problem as e:
        print(e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
