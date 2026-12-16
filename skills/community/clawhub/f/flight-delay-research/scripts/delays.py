"""Summarize matched flight occurrences from one Crawlora history response."""
import argparse
from collections import Counter
import json
import statistics
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("number", "origin", "destination"):
        parser.add_argument(name, type=str.upper)
    args = parser.parse_args()
    try:
        rows = json.load(sys.stdin)["data"]["props"]["flights"]
    except (ValueError, KeyError, TypeError):
        parser.error("expected a flight history response")
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        parser.error("missing flight list")
    seen, skipped, accepted = set(), Counter(), []
    for row in rows:
        if (row.get("flightNumber"), (row.get("origin") or {}).get("iata"),
            (row.get("destination") or {}).get("iata")) != (args.number, args.origin, args.destination):
            skipped["other route or flight"] += 1
            continue
        status = (row.get("status") or {}).get("name")
        if row.get("divertedTo") or status != "landed":
            skipped["diverted" if row.get("divertedTo") else status or "unknown"] += 1
            continue
        scheduled = row.get("scheduledDeparture")
        if type(scheduled) is not int or scheduled <= 0:
            skipped["missing scheduled departure"] += 1
            continue
        if scheduled in seen:
            skipped["duplicate departure"] += 1
            continue
        seen.add(scheduled)
        leg = {"day": row.get("activeDay"), "scheduledDeparture": scheduled}
        for event in ("Departure", "Arrival"):
            plan, actual = row.get("scheduled"+event), row.get("actual"+event)
            if all(type(t) is int and t > 0 for t in (plan, actual)):
                leg[event.lower()] = actual - plan
        accepted.append(leg)
    results = {"excluded": dict(skipped), "legs": accepted}
    for event in ("departure", "arrival"):
        seconds = [leg[event] for leg in accepted if event in leg]
        results[event] = {"observed": len(seconds), "missing": len(accepted)-len(seconds),
                          "at_least_15_min_late": sum(x >= 900 for x in seconds),
                          "median_minutes": round(statistics.median(seconds)/60, 1) if seconds else None}
    print(json.dumps(results))


if __name__ == "__main__":
    main()
