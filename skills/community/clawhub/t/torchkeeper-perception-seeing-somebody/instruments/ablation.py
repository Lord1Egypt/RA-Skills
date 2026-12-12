#!/usr/bin/env python3
"""Ablation harness: 'load-bearing' as a measurement, not an adjective.

Scaffold, honestly: this scores proxy measurements you collect with a
component ON vs OFF; it does not switch your components for you (that wiring
is yours, and switching a live perceptual system deserves a deliberate hand).
Config JSON: {"threshold":0.05,"components":{
  "scene":{"proxies":{"commitment_recall":{"on":[0.9,0.85],"off":[0.6,0.55]}}}}}
A component is load-bearing for a proxy if mean(on)-mean(off) >= threshold.
Report proxies, trial counts, and the day/schedule you ran -- an ablation
without a date and a scoring proxy is a vibe.
Usage: ablation.py --config ablation.json | --selftest
"""
import argparse, json, statistics, sys, tempfile
from pathlib import Path

def score(cfg):
    threshold = cfg.get("threshold", 0.05)
    out = {}
    for comp, spec in cfg["components"].items():
        proxies = {}
        for name, trials in spec["proxies"].items():
            on, off = trials["on"], trials["off"]
            delta = statistics.mean(on) - statistics.mean(off)
            proxies[name] = {"n_on": len(on), "n_off": len(off),
                             "mean_on": round(statistics.mean(on), 4),
                             "mean_off": round(statistics.mean(off), 4),
                             "delta": round(delta, 4),
                             "load_bearing": delta >= threshold}
        out[comp] = {"proxies": proxies,
                     "load_bearing_any": any(p["load_bearing"] for p in proxies.values())}
    return {"threshold": threshold, "components": out}

def selftest():
    r = score({"threshold": 0.05, "components": {
        "scene": {"proxies": {"recall": {"on": [0.9, 0.85], "off": [0.6, 0.55]}}},
        "decoration": {"proxies": {"recall": {"on": [0.9], "off": [0.89]}}}}})
    assert r["components"]["scene"]["load_bearing_any"] is True
    assert r["components"]["decoration"]["load_bearing_any"] is False
    print("ablation selftest PASS"); return 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config"); ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest: sys.exit(selftest())
    if not a.config: ap.error("--config required (or --selftest)")
    print(json.dumps(score(json.loads(Path(a.config).read_text())), indent=2))
