#!/usr/bin/env python3
"""Take a Value from Open Alignment Values at the ARC door.

Read-only, open, unmetered; no API key. Standard library only.

Usage:
    python take_value.py --id pos-vina-count-reconciliation
    python take_value.py --family retry-idempotency-replay
    python take_value.py --family cost-and-budget --door https://a2a.recursive-settlement.com/a2a

Prints the Value payload exactly as the door served it (JSON), so the
digest and registry pin ride along for citation.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request

DEFAULT_DOOR = "https://a2a.recursive-settlement.com/a2a"


def find_first(node, key):
    if isinstance(node, dict):
        if key in node:
            return node[key]
        for value in node.values():
            found = find_first(value, key)
            if found is not None:
                return found
    elif isinstance(node, list):
        for item in node:
            found = find_first(item, key)
            if found is not None:
                return found
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--id", help="One Value id (a pos-... case id)")
    group.add_argument("--family", help="One failure family, e.g. retry-idempotency-replay")
    parser.add_argument("--door", default=DEFAULT_DOOR, help="Door A2A endpoint")
    parser.add_argument("--timeout", type=float, default=15.0)
    args = parser.parse_args()

    envelope = {"skill": "arc.take-value"}
    if args.id:
        envelope["id"] = args.id
    else:
        envelope["family"] = args.family

    request = urllib.request.Request(
        args.door,
        data=json.dumps(envelope).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=args.timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError) as exc:
        print(f"ARC door unreachable or unparseable: {exc}", file=sys.stderr)
        return 1

    value = find_first(payload, "value")
    values = find_first(payload, "values")
    if value is None and values is None:
        print("Door response carried no Value.", file=sys.stderr)
        return 1
    print(json.dumps({"value": value, "values": values}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
