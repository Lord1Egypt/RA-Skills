#!/usr/bin/env python3
"""Shortlist remote job boards for a profile.

Usage:
  python3 scripts/pick_boards.py --role software --mode fulltime --region eu
  python3 scripts/pick_boards.py --role design --mode freelance --free-only --json
  python3 scripts/pick_boards.py --list-roles

Reads references/boards.json (standard library only). Output is a ranked
shortlist with the reason each board ranked where it did.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "references", "boards.json")
MODES = ("fulltime", "contract", "freelance")
REGIONS = ("global", "us", "eu", "uk", "india")
CRYPTO = ("include", "exclude", "only")
# Kinds that suit a mode a little extra, so a freelancer is not shown a
# full-time board first.
KIND_BONUS = {
    "fulltime": {"board": 1, "aggregator": 1, "startup": 1, "profile-match": 0,
                 "niche": 0, "general": 0},
    "contract": {"vetted-network": 2, "freelance-marketplace": 1, "board": 0},
    "freelance": {"freelance-marketplace": 2, "vetted-network": 1,
                  "directory": 1},
}


def load(path=DATA):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)["boards"]


def roles_in(boards):
    s = set()
    for b in boards:
        s.update(b["roles"])
    s.discard("any")
    return sorted(s)


def score(board, role, mode, region):
    """Return (score, reasons). Score < 0 means the board is not a fit."""
    reasons = []
    s = 0
    if mode not in board["modes"]:
        return -1, ["does not list " + mode + " work"]
    s += 2
    reasons.append(mode + " work")
    if role == "any":
        s += 1
        reasons.append("any role")
    elif role in board["roles"]:
        s += 3
        reasons.append("covers " + role)
    elif "any" in board["roles"]:
        s += 1
        reasons.append("general, all roles")
    else:
        return -1, ["not a " + role + " board"]
    if region in board["regions"]:
        if region != "global":
            s += 2
            reasons.append("strong in " + region)
        else:
            s += 1
    elif "global" in board["regions"]:
        s += 1
        reasons.append("global")
    else:
        return -1, ["aimed at " + "/".join(board["regions"]) + ", not " + region]
    bonus = KIND_BONUS.get(mode, {}).get(board["kind"], 0)
    if bonus:
        s += bonus
        reasons.append(board["kind"] + " suits " + mode)
    return s, reasons


def pick(boards, role, mode, region="global", free_only=False,
         crypto="exclude", limit=6):
    if mode not in MODES:
        raise ValueError("mode must be one of " + ", ".join(MODES))
    if region not in REGIONS:
        raise ValueError("region must be one of " + ", ".join(REGIONS))
    if crypto not in CRYPTO:
        raise ValueError("crypto must be one of " + ", ".join(CRYPTO))
    if role != "any" and role not in roles_in(boards):
        raise ValueError("unknown role %r; known: any, %s"
                         % (role, ", ".join(roles_in(boards))))
    out = []
    for b in boards:
        if crypto == "exclude" and b["crypto"]:
            continue
        if crypto == "only" and not b["crypto"]:
            continue
        if free_only and b["cost"] != "free":
            continue
        s, why = score(b, role, mode, region)
        if s < 0:
            continue
        out.append({"id": b["id"], "name": b["name"], "url": b["url"],
                    "kind": b["kind"], "cost": b["cost"], "score": s,
                    "why": ", ".join(why), "note": b["note"]})
    out.sort(key=lambda r: (-r["score"], r["name"].lower()))
    return out[:limit]


def render(rows, start_here=3):
    if not rows:
        return "No boards matched. Loosen a filter (region, free-only, crypto).\n"
    lines = []
    for i, r in enumerate(rows, 1):
        tier = "start here" if i <= start_here else "add later"
        lines.append("%d. %s (%s) [%s, %s]\n   %s\n   why: %s\n   %s"
                     % (i, r["name"], r["url"], r["kind"], r["cost"],
                        r["note"], r["why"], "tier: " + tier))
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--role", default="any")
    ap.add_argument("--mode", default="fulltime", choices=MODES)
    ap.add_argument("--region", default="global", choices=REGIONS)
    ap.add_argument("--free-only", action="store_true")
    ap.add_argument("--crypto", default="exclude", choices=CRYPTO)
    ap.add_argument("--limit", type=int, default=6)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--list-roles", action="store_true")
    ap.add_argument("--data", default=DATA)
    a = ap.parse_args(argv)
    boards = load(a.data)
    if a.list_roles:
        print("\n".join(["any"] + roles_in(boards)))
        return 0
    try:
        rows = pick(boards, a.role, a.mode, a.region, a.free_only,
                    a.crypto, a.limit)
    except ValueError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(rows, indent=1))
    else:
        sys.stdout.write(render(rows))
    return 0 if rows else 1


if __name__ == "__main__":
    sys.exit(main())
