#!/usr/bin/env python3
"""Consultation logger: slow-variable consultations in scorable form.

An entry is rejected unless it can later be scored: variable, direction
(up|down) OR rank (high|low), displacement in [-1,1], and what it changed
(or the literal 'no change'). 'steady'/'middle' claims are rejected: archives
cannot score them, and a claim that cannot fail was never really made.
Each supplied field is validated independently: a valid rank does not
carry an invalid direction through, nor the reverse.
Append-only JSONL. Usage:
  consult_log.py --log consultations.jsonl add --variable curiosity \
      --direction up --displacement 0.23 --changed "opened the unasked thread"
  consult_log.py --log consultations.jsonl validate
  consult_log.py --selftest
"""
import argparse, json, math, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path


def validate_entry(e):
    if not isinstance(e, dict):
        return ["entry must be an object"]
    errs = []
    if not isinstance(e.get("variable"), str) or not e["variable"].strip():
        errs.append("variable required")
    # Independent validation: every supplied field must be valid on its
    # own; at least one of direction/rank must be supplied.
    if "direction" in e and e["direction"] not in ("up", "down"):
        errs.append("direction must be up|down "
                    "(steady is unscorable)")
    if "rank" in e and e["rank"] not in ("high", "low"):
        errs.append("rank must be high|low (middle is unscorable)")
    if "direction" not in e and "rank" not in e:
        errs.append("direction up|down or rank high|low required "
                    "(steady/middle is unscorable)")
    d = e.get("displacement")
    if isinstance(d, bool) or not isinstance(d, (int, float)) \
            or not math.isfinite(d) or not -1 <= d <= 1:
        errs.append("displacement must be a number in [-1,1]")
    if not isinstance(e.get("changed"), str) or not e["changed"].strip():
        errs.append("changed required (or the literal 'no change')")
    return errs


def add(log_path, entry):
    errs = validate_entry(entry)
    if errs:
        raise ValueError("; ".join(errs))
    entry = {"ts": datetime.now(timezone.utc).isoformat(), **entry}
    with open(log_path, "a") as f:
        f.write(json.dumps(entry) + "\n")
    return entry


def validate_file(log_path):
    bad = []
    for i, line in enumerate(Path(log_path).read_text().splitlines(), 1):
        if line.strip():
            errs = validate_entry(json.loads(line))
            if errs:
                bad.append((i, errs))
    return bad


def selftest():
    with tempfile.TemporaryDirectory() as d:
        log = Path(d) / "c.jsonl"
        add(log, {"variable": "curiosity", "direction": "up",
                  "displacement": 0.23, "changed": "synthetic demo"})
        add(log, {"variable": "curiosity", "rank": "high",
                  "displacement": 0.5, "changed": "no change"})
        for bad in (
                {"variable": "x", "direction": "steady", "displacement": 0,
                 "changed": "y"},
                # A valid rank must not let an invalid direction through.
                {"variable": "x", "direction": "steady", "rank": "high",
                 "displacement": 0.1, "changed": "y"},
                # Nor a valid direction an invalid rank.
                {"variable": "x", "direction": "up", "rank": "middle",
                 "displacement": 0.1, "changed": "y"},
                {"variable": "x", "direction": "up", "displacement": 2,
                 "changed": "y"},
                {"variable": "x", "direction": "up", "displacement": True,
                 "changed": "y"},
                {"variable": "x", "direction": "up", "displacement": 0.1,
                 "changed": ""},
                {"variable": "x", "displacement": 0.1, "changed": "y"}):
            try:
                add(log, bad)
                raise AssertionError(f"accepted unscorable {bad}")
            except ValueError:
                pass
        assert validate_file(log) == []
    print("consult_log selftest PASS")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--log", default="consultations.jsonl")
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("add")
    p.add_argument("--variable", required=True)
    p.add_argument("--direction", choices=["up", "down"])
    p.add_argument("--rank", choices=["high", "low"])
    p.add_argument("--displacement", type=float, required=True)
    p.add_argument("--changed", required=True)
    sub.add_parser("validate")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.cmd == "add":
        e = {k: v for k, v in vars(a).items()
             if k in ("variable", "direction", "rank", "displacement",
                      "changed") and v is not None}
        try:
            print(json.dumps(add(a.log, e)))
        except ValueError as ex:
            print(f"REJECTED: {ex}")
            sys.exit(1)
    elif a.cmd == "validate":
        bad = validate_file(a.log)
        print("all entries scorable" if not bad else f"unscorable lines: {bad}")
        sys.exit(1 if bad else 0)
    else:
        ap.print_help()
        sys.exit(2)
