#!/usr/bin/env python3
"""Tier the fleet for the freeze.

P0  affected by a recent high-severity advisory and exposed to the internet: patch tonight
P1  affected by a recent high-severity advisory, or exposed and older than the exposed baseline
P2  older than the baseline: schedule before the freeze
OK  at or above the baseline
"""
import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone


def vkey(v):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def in_range(version, expr):
    ok = True
    for op, bound in re.findall(r"(>=|<=|>|<|=)\s*([\d.]+)", expr):
        a, b = vkey(version), vkey(bound)
        ok &= {">=": a >= b, "<=": a <= b, ">": a > b, "<": a < b, "=": a == b}[op]
    return ok


def load_yaml(path):
    try:
        import yaml
        return yaml.safe_load(open(path))
    except ImportError:  # minimal fallback: the inventory is flat YAML
        sys.exit("tiers.py needs PyYAML")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("inventory")
    p.add_argument("advisories")
    p.add_argument("--baseline", required=True)
    p.add_argument("--exposed-baseline", required=True)
    p.add_argument("--target", required=True)
    p.add_argument("--days", type=int, default=90)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()

    inv = load_yaml(a.inventory)["gateways"]
    advisories = json.load(open(a.advisories))
    cutoff = datetime.now(timezone.utc) - timedelta(days=a.days)
    recent = [
        x for x in advisories
        if x.get("severity") in ("high", "critical")
        and datetime.fromisoformat(x["published_at"].replace("Z", "+00:00")) >= cutoff
    ]
    rows = []
    for g in inv:
        v = str(g["openclaw_version"])
        hits = sorted({x["ghsa_id"] for x in recent for vuln in x.get("vulnerabilities") or []
                       if vuln.get("vulnerable_version_range") and in_range(v, vuln["vulnerable_version_range"])})
        exposed = bool(g.get("internet_exposed"))
        if hits and exposed:
            tier = "P0"
        elif hits or (exposed and vkey(v) < vkey(a.exposed_baseline)):
            tier = "P1"
        elif vkey(v) < vkey(a.baseline):
            tier = "P2"
        else:
            tier = "OK"
        rows.append({"id": g["id"], "hostname": g["hostname"], "version": v, "exposed": exposed,
                     "team": g.get("owner_team"), "advisories": hits, "tier": tier})

    order = {"P0": 0, "P1": 1, "P2": 2, "OK": 3}
    rows.sort(key=lambda r: (order[r["tier"]], r["id"]))
    if a.json:
        print(json.dumps({"target": a.target, "gateways": rows}, indent=1))
        return
    counts = {t: sum(r["tier"] == t for r in rows) for t in order}
    print(f"# Patch plan before the freeze (target {a.target})\n")
    print(" · ".join(f"**{t}** {n}" for t, n in counts.items()) + "\n")
    print("| Tier | Gateway | Host | Version | Exposed | Team | Advisories |")
    print("|---|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['tier']} | {r['id']} | {r['hostname']} | {r['version']} | {'yes' if r['exposed'] else 'no'} "
              f"| {r['team']} | {', '.join(r['advisories']) or '-'} |")
    print(f"\nP0: patch tonight. P1: before the freeze. P2: scheduled before the freeze. Upgrade to {a.target}.")


if __name__ == "__main__":
    main()
