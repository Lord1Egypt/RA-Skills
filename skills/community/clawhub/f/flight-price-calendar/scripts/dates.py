"""Rank positive indicative daily fares for the requested window on stdin."""
import argparse
from datetime import date
import json
import math
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("start", type=date.fromisoformat)
parser.add_argument("end", type=date.fromisoformat)
parser.add_argument("--weekends", action="store_true")
parser.add_argument("--limit", type=int, choices=range(1, 32), default=5, metavar="1..31")
args = parser.parse_args()
if args.start > args.end:
    parser.error("start must precede or equal end")
try:
    data = json.load(sys.stdin)["data"]
    result = {k: data[k] for k in ("origin", "destination", "market", "currency")}
    result.update(trip_type=data.get("trip_type", "one_way"),
                  fixed_departure=data.get("fixed_departure", False),
                  start_date=data.get("start_date"), direct_only=data.get("direct_only"))
    fares = {}
    for row in data["days"]:
        day = date.fromisoformat(row["date"])
        if not args.start <= day <= args.end or (args.weekends and day.weekday() < 5):
            continue
        if row.get("currency", data["currency"]) != data["currency"]:
            parser.error("calendar contains mixed currencies")
        price = row.get("price")
        if type(price) in (int, float) and math.isfinite(price) and price > 0:
            fares[day] = min(price, fares.get(day, price))
    eligible = sum(not args.weekends or date.fromordinal(i).weekday() >= 5
                   for i in range(args.start.toordinal(), args.end.toordinal()+1))
    ranked = sorted(fares, key=lambda day: (fares[day], day))
    result.update(priced_days=len(fares), unpriced_days=eligible-len(fares),
                  cheapest=[{"date": d.isoformat(), "price": fares[d]} for d in ranked[:args.limit]])
    print(json.dumps(result))
except (TypeError, ValueError, KeyError, AttributeError) as error:
    parser.error(f"expected one daily price calendar: {error}")
