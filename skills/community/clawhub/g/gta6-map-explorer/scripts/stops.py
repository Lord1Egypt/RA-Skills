"""Choose nearby GTA VI stops from a GTABase response on stdin. No network or writes."""
import argparse
import json
import math
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("category", help="exact category ID")
parser.add_argument("start", help="starting marker ID (excluded from stops)")
parser.add_argument("--done", type=argparse.FileType("r"), help="one completed marker ID per line")
parser.add_argument("--limit", type=int, default=5, choices=range(1, 51), metavar="1..50")
args = parser.parse_args()


def point(marker):
    x, y = marker.get("x"), marker.get("y")
    return all(type(v) in (float, int) and math.isfinite(v) for v in (x, y))


try:
    data = json.load(sys.stdin)["data"]
    markers = data["markers"]
    by_id = {str(m["id"]): m for m in markers}
    if len(by_id) != len(markers):
        parser.error("ambiguous marker IDs")
    if args.category not in {str(c["id"]) for c in data["categories"]}:
        parser.error("unknown category ID")
    if args.start not in by_id or not point(by_id[args.start]):
        parser.error("choose a starting marker with numeric coordinates")
    done = {line.strip() for line in args.done or [] if line.strip()}
    candidates = {i: m for i, m in by_id.items() if str(m["category"]) == args.category
                  and i != args.start and i not in done}
    pool = {i: m for i, m in candidates.items() if point(m)}
    result = dict(updated=data["updated"], attribution=data["attribution"],
                  unknown_done=sorted(done - by_id.keys()), missing_coordinates=len(candidates)-len(pool),
                  eligible=len(pool), stops=[])
    current = by_id[args.start]
    while pool and len(result["stops"]) < args.limit:
        def distance(i):
            return math.hypot(pool[i]["x"]-current["x"], pool[i]["y"]-current["y"]), i
        current = pool.pop(min(pool, key=distance))
        result["stops"].append({k: current[k] for k in ("id", "x", "y", "category")})
    json.dump(result, sys.stdout, ensure_ascii=False)
    print()
except (KeyError, ValueError, TypeError, AttributeError) as error:
    parser.error(f"invalid map response: {error}")
