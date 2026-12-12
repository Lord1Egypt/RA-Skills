#!/usr/bin/env python3
"""Perceptual fold: fold subsystem outputs into one honest report.

Config JSON: {"systems":[{"name":"scene","path":"scene.md","max_age_s":300}],
 "previous_fold":"fold.json"}  Paths are relative to the config file.
Evidence JSONL (optional): {"system":"scene","event":"shutdown|startup|restart",
 "ts":"2026-01-01T00:00:00+00:00"} -- naps are inferred post-hoc by pairing
shutdown->next startup, so deaths the fold itself shared still get counted.
Ledger counts JSON (optional): {"scene": 3} -- diagnose-vs-ledger agreement.
Usage: fold.py --config fold.json [--evidence ev.jsonl] [--ledger-counts c.json]
       fold.py --selftest
"""
import argparse, json, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

def parse_ts(s): return datetime.fromisoformat(s.replace("Z", "+00:00"))

def infer_naps(evidence):
    """Pair shutdown->next startup per system; a lone restart = 1 inferred nap."""
    naps, open_down = {}, {}
    for e in sorted(evidence, key=lambda x: x["ts"]):
        sysname, kind, ts = e["system"], e["event"], parse_ts(e["ts"])
        naps.setdefault(sysname, {"count": 0, "downtime_s": 0.0, "unknown_duration": 0})
        if kind == "shutdown":
            open_down[sysname] = ts
        elif kind == "startup" and sysname in open_down:
            naps[sysname]["count"] += 1
            naps[sysname]["downtime_s"] += (ts - open_down.pop(sysname)).total_seconds()
        elif kind == "restart":
            naps[sysname]["count"] += 1
            naps[sysname]["unknown_duration"] += 1
    for sysname in open_down:  # still down at end of evidence: count, duration unknown
        naps[sysname]["count"] += 1; naps[sysname]["unknown_duration"] += 1
    return naps

def fold(config_path, evidence_path=None, ledger_path=None, now=None):
    cfg_p = Path(config_path); cfg = json.loads(cfg_p.read_text())
    now = now or datetime.now(timezone.utc)
    systems, impaired = [], []
    for s in cfg["systems"]:
        p = cfg_p.parent / s["path"]
        if p.exists():
            mtime = datetime.fromtimestamp(p.stat().st_mtime, timezone.utc)
            age = (now - mtime).total_seconds()
            alive = age <= s["max_age_s"]
            prov = {"source": str(p), "source_mtime": mtime.isoformat()}
        else:
            age, alive, prov = None, False, {"source": str(p), "source_mtime": None}
        if not alive: impaired.append(s["name"])
        systems.append({"name": s["name"], "alive": alive, "output_age_s": age,
                        "max_age_s": s["max_age_s"], "provenance": prov})
    fold_age = None
    prev = cfg.get("previous_fold")
    if prev and (cfg_p.parent / prev).exists():
        try:
            prev_ts = parse_ts(json.loads((cfg_p.parent / prev).read_text())["folded_at"])
            fold_age = (now - prev_ts).total_seconds()
            if fold_age > cfg.get("max_fold_age_s", 300): impaired.append("fold-itself")
        except Exception:
            impaired.append("fold-itself-unreadable")
    report = {"folded_at": now.isoformat(), "fold_age_s": fold_age,
              "overall": "whole" if not impaired else "impaired",
              "impaired": impaired, "systems": systems}
    if evidence_path:
        ev = [json.loads(l) for l in Path(evidence_path).read_text().splitlines() if l.strip()]
        report["inferred_naps"] = infer_naps(ev)
        if ledger_path:
            ledger = json.loads(Path(ledger_path).read_text())
            disagree = {k: {"inferred": v["count"], "ledger": ledger.get(k)}
                        for k, v in report["inferred_naps"].items()
                        if ledger.get(k) != v["count"]}
            report["diagnose_ledger_agreement"] = {
                "agree": not disagree, "disagreements": disagree}
    return report

def selftest():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); (d / "scene.md").write_text("synthetic")
        (d / "fold.json").write_text(json.dumps(
            {"systems": [{"name": "scene", "path": "scene.md", "max_age_s": 99999},
                         {"name": "gone", "path": "nope.md", "max_age_s": 60}]}))
        (d / "ev.jsonl").write_text("\n".join(json.dumps(e) for e in [
            {"system": "scene", "event": "shutdown", "ts": "2026-01-01T00:00:00+00:00"},
            {"system": "scene", "event": "startup", "ts": "2026-01-01T00:10:00+00:00"},
            {"system": "gone", "event": "restart", "ts": "2026-01-01T01:00:00+00:00"}]))
        (d / "counts.json").write_text(json.dumps({"scene": 1, "gone": 1}))
        r = fold(d / "fold.json", d / "ev.jsonl", d / "counts.json")
        assert r["overall"] == "impaired" and r["impaired"] == ["gone"], r
        assert r["inferred_naps"]["scene"] == {"count": 1, "downtime_s": 600.0, "unknown_duration": 0}
        assert r["inferred_naps"]["gone"]["unknown_duration"] == 1
        assert r["diagnose_ledger_agreement"]["agree"] is True
        assert all("provenance" in s for s in r["systems"])
    print("fold selftest PASS"); return 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config"); ap.add_argument("--evidence")
    ap.add_argument("--ledger-counts"); ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest: sys.exit(selftest())
    if not a.config: ap.error("--config required (or --selftest)")
    print(json.dumps(fold(a.config, a.evidence, a.ledger_counts), indent=2))
