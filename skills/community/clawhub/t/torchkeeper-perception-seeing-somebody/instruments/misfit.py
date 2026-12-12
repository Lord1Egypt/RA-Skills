#!/usr/bin/env python3
"""Misfit log validator: surprise must revise the card, or be explained.

A somebody is known by the misfit -- the thing that does not fit the ledger.
Filing surprise as noise is how a card becomes a cage. Each entry (JSONL):
 {"date":"2026-01-01","surprise":"what did not fit","due":"2026-01-08",
  "card_revision":"what changed on the card"  OR  "explanation":"why not",
  "resolved":true}
Unresolved entries past due are flagged OVERDUE (exit 1).
Usage: misfit.py --log misfits.jsonl [--today YYYY-MM-DD] | --selftest
"""
import argparse, json, sys, tempfile
from datetime import date
from pathlib import Path

def check(entries, today=None):
    today = today or date.today()
    problems = []
    for i, e in enumerate(entries, 1):
        if not (e.get("surprise") or "").strip():
            problems.append((i, "surprise required"))
        if e.get("resolved"):
            if not ((e.get("card_revision") or "").strip()
                    or (e.get("explanation") or "").strip()):
                problems.append((i, "resolved without card_revision or explanation"))
        else:
            due = e.get("due")
            if not due:
                problems.append((i, "unresolved entry needs a due date"))
            elif date.fromisoformat(due) < today:
                problems.append((i, f"OVERDUE since {due}: revise the card or explain"))
    return problems

def selftest():
    entries = [
        {"date": "2026-01-01", "surprise": "synthetic surprise", "due": "2026-01-08",
         "card_revision": "synthetic revision", "resolved": True},
        {"date": "2026-01-02", "surprise": "synthetic, still open", "due": "2026-01-03",
         "resolved": False},
        {"date": "2026-01-02", "surprise": "synthetic, closed empty", "resolved": True}]
    p = check(entries, today=date(2026, 1, 10))
    assert len(p) == 2 and "OVERDUE" in p[0][1], p
    assert check(entries[:1], today=date(2026, 1, 10)) == []
    print("misfit selftest PASS"); return 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--log"); ap.add_argument("--today")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest: sys.exit(selftest())
    if not a.log: ap.error("--log required (or --selftest)")
    entries = [json.loads(l) for l in Path(a.log).read_text().splitlines() if l.strip()]
    problems = check(entries, date.fromisoformat(a.today) if a.today else None)
    if problems:
        for i, msg in problems: print(f"line {i}: {msg}")
        sys.exit(1)
    print(f"{len(entries)} misfit(s), all revised or explained, none overdue")
