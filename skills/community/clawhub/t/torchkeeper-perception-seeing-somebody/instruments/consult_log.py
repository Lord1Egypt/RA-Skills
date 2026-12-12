#!/usr/bin/env python3
"""Consultation logger: slow-variable consultations in scorable form.

An entry is rejected unless it can later be scored: variable, direction
(up|down) OR rank (high|low), displacement in [-1,1], and what it changed
(or the literal 'no change'). 'steady'/'middle' claims are rejected: archives
cannot score them, and a claim that cannot fail was never really made.
Append-only JSONL. Usage:
  consult_log.py --log consultations.jsonl add --variable curiosity \
      --direction up --displacement 0.23 --changed "opened the unasked thread"
  consult_log.py --log consultations.jsonl validate
  consult_log.py --selftest
"""
import argparse, json, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

def validate_entry(e):
    errs = []
    if not e.get("variable"): errs.append("variable required")
    if e.get("direction") not in ("up", "down") and e.get("rank") not in ("high", "low"):
        errs.append("direction up|down or rank high|low required (steady/middle is unscorable)")
    d = e.get("displacement")
    if not isinstance(d, (int, float)) or not -1 <= d <= 1:
        errs.append("displacement must be a number in [-1,1]")
    if not (e.get("changed") or "").strip():
        errs.append("changed required (or the literal 'no change')")
    return errs

def add(log_path, entry):
    errs = validate_entry(entry)
    if errs: raise ValueError("; ".join(errs))
    entry = {"ts": datetime.now(timezone.utc).isoformat(), **entry}
    with open(log_path, "a") as f: f.write(json.dumps(entry) + "\n")
    return entry

def validate_file(log_path):
    bad = []
    for i, line in enumerate(Path(log_path).read_text().splitlines(), 1):
        if line.strip():
            errs = validate_entry(json.loads(line))
            if errs: bad.append((i, errs))
    return bad

def selftest():
    with tempfile.TemporaryDirectory() as d:
        log = Path(d) / "c.jsonl"
        add(log, {"variable": "curiosity", "direction": "up",
                  "displacement": 0.23, "changed": "synthetic demo"})
        for bad in ({"variable": "x", "direction": "steady", "displacement": 0, "changed": "y"},
                    {"variable": "x", "direction": "up", "displacement": 2, "changed": "y"},
                    {"variable": "x", "direction": "up", "displacement": 0.1, "changed": ""}):
            try:
                add(log, bad); raise AssertionError(f"accepted unscorable {bad}")
            except ValueError:
                pass
        assert validate_file(log) == []
    print("consult_log selftest PASS"); return 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--log", default="consultations.jsonl")
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("add"); p.add_argument("--variable", required=True)
    p.add_argument("--direction", choices=["up", "down"])
    p.add_argument("--rank", choices=["high", "low"])
    p.add_argument("--displacement", type=float, required=True)
    p.add_argument("--changed", required=True)
    sub.add_parser("validate")
    a = ap.parse_args()
    if a.selftest: sys.exit(selftest())
    if a.cmd == "add":
        e = {k: v for k, v in vars(a).items()
             if k in ("variable", "direction", "rank", "displacement", "changed") and v is not None}
        try: print(json.dumps(add(a.log, e)))
        except ValueError as ex: print(f"REJECTED: {ex}"); sys.exit(1)
    elif a.cmd == "validate":
        bad = validate_file(a.log)
        print("all entries scorable" if not bad else f"unscorable lines: {bad}")
        sys.exit(1 if bad else 0)
    else:
        ap.print_help(); sys.exit(2)
