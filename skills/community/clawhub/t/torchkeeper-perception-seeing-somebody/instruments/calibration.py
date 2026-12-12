#!/usr/bin/env python3
"""Calibration scorer: plan-to-deed closure + regime-claim verdicts.

Input JSON: {"plans":[{"id":"p1","done":true}],
 "claims":[{"id":"c1","verdict":"agree|disagree|unscorable"}]}
Headline includes unscorable share; >20% unscorable trips the wire (exit 1
with --strict). Unscorable is counted, never reclassified.
Usage: calibration.py --input cal.json [--strict] | --selftest
"""
import argparse, json, sys, tempfile
from pathlib import Path

UNSCORABLE_LIMIT = 0.20

def score(data):
    plans = data.get("plans", []); claims = data.get("claims", [])
    closure = (sum(1 for p in plans if p.get("done")) / len(plans)) if plans else None
    counts = {v: sum(1 for c in claims if c.get("verdict") == v)
              for v in ("agree", "disagree", "unscorable")}
    bad = [c for c in claims if c.get("verdict") not in counts]
    share = counts["unscorable"] / len(claims) if claims else 0.0
    return {"plans": len(plans), "plan_to_deed_closure": closure,
            "claims": len(claims), **counts, "unscorable_share": round(share, 4),
            "unscorable_tripwire": share > UNSCORABLE_LIMIT,
            "invalid_verdicts": len(bad)}

def selftest():
    r = score({"plans": [{"done": True}, {"done": True}, {"done": False}, {"done": True}],
               "claims": [{"verdict": v} for v in
                          ["agree"] * 6 + ["disagree"] + ["unscorable"] * 3]})
    assert r["plan_to_deed_closure"] == 0.75 and r["unscorable_share"] == 0.3
    assert r["unscorable_tripwire"] is True
    r2 = score({"plans": [], "claims": [{"verdict": "agree"}] * 9 + [{"verdict": "unscorable"}]})
    assert r2["unscorable_tripwire"] is False and r2["plan_to_deed_closure"] is None
    print("calibration selftest PASS"); return 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input"); ap.add_argument("--strict", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest: sys.exit(selftest())
    if not a.input: ap.error("--input required (or --selftest)")
    r = score(json.loads(Path(a.input).read_text()))
    print(json.dumps(r, indent=2))
    if r["unscorable_tripwire"]:
        print(f"TRIPWIRE: unscorable share {r['unscorable_share']:.0%} > 20% — "
              "phrase claims in scorable form at logging time.")
    sys.exit(1 if (a.strict and r["unscorable_tripwire"]) else 0)
