"""Compute observed pace from three OpenF1 responses, supplied as a JSON array."""
import argparse
import json
import math
import statistics
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("session", type=int)
parser.add_argument("driver", type=int)
args = parser.parse_args()


def records(payloads, key):
    sources = [p["data"][key] for p in payloads if key in p["data"]]
    if len(sources) != 1 or not isinstance(sources[0], list):
        parser.error(f"expected one {key} response")
    return [row for row in sources[0] if row["session_key"] == args.session
            and row["driver_number"] == args.driver]


try:
    inputs = json.load(sys.stdin)
    stints = records(inputs, "stints")
    laps = records(inputs, "laps")
    stops = records(inputs, "pit")
    if not stints or not laps:
        parser.error("no matching stints or laps for this session and driver")
    pit_laps = {row["lap_number"] for row in stops}
    times = {}
    for row in laps:
        lap, seconds = row["lap_number"], row.get("lap_duration")
        if lap == 1 or lap in pit_laps or row.get("is_pit_out_lap") is not False:
            continue
        if type(seconds) in (int, float) and math.isfinite(seconds) and seconds > 0:
            if lap in times and times[lap] != seconds:
                parser.error(f"conflicting times for lap {lap}")
            times[lap] = seconds
    result = []
    for stint in stints:
        start, end = stint.get("lap_start"), stint.get("lap_end")
        usable = sorted(n for n in times if start <= n <= end) if start and end else []
        result.append(dict(stint=stint["stint_number"], compound=stint.get("compound"),
                           start=start, end=end, laps_used=usable,
                           median_seconds=round(statistics.median(times[n] for n in usable), 3)
                           if usable else None))
    print(json.dumps(result))
except (TypeError, KeyError, ValueError, AttributeError) as error:
    parser.error(f"invalid race input: {error}")
