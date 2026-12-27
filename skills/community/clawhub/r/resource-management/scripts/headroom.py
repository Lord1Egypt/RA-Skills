#!/usr/bin/env python3
"""Say when each resource runs out, or how much will go unused at its reset.

Usage
    python3 headroom.py readings.csv
    python3 headroom.py readings.csv --now 2030-01-05T09:00
    python3 headroom.py - < readings.csv

The CSV needs a header row and these columns.
    name       what it is, such as "model plan" or "main disk"
    at         when the reading was taken, ISO format such as 2030-01-05T09:00
    used       amount used at that time
    limit      the most there can be, in the same unit
    resets_at  optional, when it next goes back to zero

Give at least two readings for each name. Leave out a reading that failed.
Never enter a failed reading as 0. Times without a timezone are taken as this
computer's local time.

The rate comes from readings since the last clear fall in use, because that
means a reset or a clean-up. A dip of up to 2% of the limit is treated as normal
wobble. It is a straight line, so a quiet weekend or a big job to come will make
it wrong. Reads one file, writes nothing, no network calls.
"""
import argparse
import csv
import sys
from datetime import datetime, timedelta, timezone

NEEDED = ("name", "at", "used", "limit")


def when(text):
    text = text.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    t = datetime.fromisoformat(text)
    return t if t.tzinfo else t.astimezone()


def load(handle):
    rows = csv.DictReader(handle)
    missing = [c for c in NEEDED if c not in (rows.fieldnames or [])]
    if missing:
        raise ValueError("missing column " + ", ".join(missing))
    out = {}
    for n, row in enumerate(rows, start=2):
        try:
            name = row["name"].strip()
            used, limit = float(row["used"]), float(row["limit"])
            if not name or not (0 <= used < float("inf")) or not (0 < limit < float("inf")):
                raise ValueError("needs a name, used of 0 or more and a limit above 0")
            reset = (row.get("resets_at") or "").strip()
            out.setdefault(name, []).append(
                {"at": when(row["at"]), "used": used, "limit": limit,
                 "reset": when(reset) if reset else None})
        except (ValueError, AttributeError, TypeError) as err:
            raise ValueError(f"line {n} can't be read ({err})") from None
    return out


def span(delta):
    hours = delta.total_seconds() / 3600
    if hours < 1:
        return "under an hour"
    if hours >= 48:
        return f"{hours / 24:.1f} days"
    return "1 hour" if round(hours) == 1 else f"{hours:.0f} hours"


def new_period(before, after, low):
    """True if the resource was reset, cleaned up or resized between two readings."""
    if before["limit"] != after["limit"]:
        return True
    if before["reset"] and before["reset"] <= after["at"]:
        return True
    if before["reset"] and after["reset"] and abs(before["reset"] - after["reset"]) > timedelta(minutes=10):
        return True
    fall = before["used"] - low
    return fall > 0.02 * after["limit"] or (fall > 0 and low < before["used"] / 2)


def assess(readings, now):
    """Return (sort key, message) for one resource."""
    rows = sorted((r for r in readings if r["at"] <= now), key=lambda r: r["at"])
    last_sort = datetime.max.replace(tzinfo=timezone.utc)
    if not rows:
        return last_sort, "every reading is dated after now, so check the timezone"
    last = rows[-1]
    left = 100 * max(0.0, last["limit"] - last["used"]) / last["limit"]
    late = len(readings) - len(rows)
    shown = "Under 1" if 0 < left < 1 else f"{left:.0f}"
    head = f"{shown}% left at the last reading, {span(now - last['at'])} ago"
    if late:
        head += f". Ignored {late} dated after now, so check the timezone"
    reset = last["reset"]
    if reset and reset <= now:
        return last_sort, head + ". It has reset since then, so take a new reading"
    if last["used"] >= last["limit"]:
        return now, head + (f". Used up until the reset in {span(reset - now)}" if reset else ". Full at that reading")
    start = len(rows) - 1
    low = last["used"]
    while start > 0 and not new_period(rows[start - 1], rows[start], low):
        start -= 1
        low = min(low, rows[start]["used"])
    first = rows[start]
    hours = (last["at"] - first["at"]).total_seconds() / 3600
    if hours <= 0:
        return reset or last_sort, head + ". Needs two readings since the last reset, clean-up or change of limit to give a rate"
    rate = max(0.0, last["used"] - first["used"]) / hours
    basis = f" (rate from {len(rows) - start} readings over {span(last['at'] - first['at'])})"
    if rate > 0:
        hours_left = (last["limit"] - last["used"]) / rate
        # Cap the sum so a tiny rate can't overflow the calendar.
        out = last["at"] + timedelta(hours=min(hours_left, 24 * 3650))
        if out <= now:
            return now, head + ". At that pace it has already run out, so take a new reading" + basis
        if not reset or out < reset:
            if hours_left > 24 * 3650:
                return last_sort, head + ". Over ten years left at this pace" + basis
            text = f". Runs out in {span(out - now)}"
            if reset:
                text += f", {span(reset - out)} before it resets"
            return out, head + text + basis
    if reset:
        used = last["used"] + rate * (reset - last["at"]).total_seconds() / 3600
        spare = 100 * max(0.0, last["limit"] - used) / last["limit"]
        return reset, head + f". Lasts until the reset in {span(reset - now)}, with about {spare:.0f}% going unused" + basis
    return last_sort, head + ". Wasn't growing" + basis


def main():
    ap = argparse.ArgumentParser(description="When does each resource run out, or how much goes unused?")
    ap.add_argument("csv", help="file of readings, or - for standard input")
    ap.add_argument("--now", help="work it out as of this time (ISO format)")
    args = ap.parse_args()
    try:
        now = when(args.now) if args.now else datetime.now(timezone.utc)
        if args.csv == "-":
            sys.stdin.reconfigure(encoding="utf-8-sig")
            data = load(sys.stdin)
        else:
            with open(args.csv, newline="", encoding="utf-8-sig") as handle:
                data = load(handle)
    except (OSError, ValueError) as err:
        print(f"Can't read the readings. {err}", file=sys.stderr)
        return 2
    if not data:
        print("No readings in the file.", file=sys.stderr)
        return 2
    results = [(*assess(rows, now), name) for name, rows in data.items()]
    for _, message, name in sorted(results, key=lambda r: (r[0], r[2])):
        print(f"{name}. {message}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
