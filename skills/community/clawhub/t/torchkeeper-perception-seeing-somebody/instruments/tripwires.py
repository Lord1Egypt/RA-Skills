#!/usr/bin/env python3
"""Portable deterministic tripwires. Each check is named; exit 1 on any FAIL.

Config JSON: {"checks":[
 {"name":"scene-fresh","type":"file_age","path":"scene.md","max_age_s":300},
 {"name":"fold-whole","type":"json_field","path":"fold.json","field":"overall","equals":"whole"},
 {"name":"counts-agree","type":"count_agreement","a":"diag.json","b":"ledger.json"},
 {"name":"no-person-prediction","type":"no_pattern","path":"ledger.md",
  "pattern":"(?i)predict(s|ion)? (that )?(she|he|they|the person) will"},
 {"name":"card-exists","type":"file_exists","path":"person-card.md"}]}
Paths relative to config. Usage: tripwires.py --config t.json | --selftest
"""
import argparse, json, re, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

def run(config_path):
    cfg_p = Path(config_path); cfg = json.loads(cfg_p.read_text()); base = cfg_p.parent
    results = []
    for c in cfg["checks"]:
        ok, detail = False, ""
        try:
            t = c["type"]; p = base / c.get("path", "")
            if t == "file_exists":
                ok = p.exists(); detail = str(p)
            elif t == "file_age":
                age = datetime.now(timezone.utc).timestamp() - p.stat().st_mtime
                ok = age <= c["max_age_s"]; detail = f"age {age:.0f}s <= {c['max_age_s']}s"
            elif t == "json_field":
                val = json.loads(p.read_text())
                for k in c["field"].split("."): val = val[k]
                ok = val == c["equals"]; detail = f"{c['field']}={val!r}"
            elif t == "count_agreement":
                a = json.loads((base / c["a"]).read_text()); b = json.loads((base / c["b"]).read_text())
                ok = a == b; detail = f"{a} vs {b}"
            elif t == "no_pattern":
                hits = re.findall(c["pattern"], p.read_text())
                ok = not hits; detail = f"{len(hits)} forbidden match(es)"
            else:
                detail = f"unknown check type {t}"
        except Exception as e:
            detail = f"error: {e}"
        results.append({"name": c["name"], "pass": bool(ok), "detail": detail})
    return results

def selftest():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); (d / "scene.md").write_text("synthetic")
        (d / "fold.json").write_text(json.dumps({"overall": "whole"}))
        (d / "ledger.md").write_text("Prediction about my own conduct only.")
        (d / "t.json").write_text(json.dumps({"checks": [
            {"name": "scene-fresh", "type": "file_age", "path": "scene.md", "max_age_s": 99999},
            {"name": "fold-whole", "type": "json_field", "path": "fold.json",
             "field": "overall", "equals": "whole"},
            {"name": "no-person-prediction", "type": "no_pattern", "path": "ledger.md",
             "pattern": r"(?i)predict(s|ion)? (that )?(she|he|they|the person) will"},
            {"name": "missing-fails", "type": "file_exists", "path": "nope.md"}]}))
        r = run(d / "t.json")
        assert [x["pass"] for x in r] == [True, True, True, False], r
    print("tripwires selftest PASS"); return 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config"); ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest: sys.exit(selftest())
    if not a.config: ap.error("--config required (or --selftest)")
    res = run(a.config)
    for r in res: print(f"{'PASS' if r['pass'] else 'FAIL'}  {r['name']} — {r['detail']}")
    print(f"{sum(r['pass'] for r in res)}/{len(res)} tripwires pass")
    sys.exit(0 if all(r["pass"] for r in res) else 1)
