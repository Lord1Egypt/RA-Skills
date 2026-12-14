#!/usr/bin/env python3
"""Ablation harness: 'load-bearing' as a measurement, not an adjective.

Scaffold, honestly: this scores proxy measurements you collect with a
component ON vs OFF; it does not switch your components for you (that wiring
is yours, and switching a live perceptual system deserves a deliberate hand).

Matched trials are preferred -- the same task/schedule run with the
component on and off -- because pairing removes task difficulty from the
comparison:

 {"threshold":0.05,"components":{"scene":{"proxies":{
   "commitment_recall":{"direction":"higher_is_better",
     "pairs":[[0.9,0.6],[0.85,0.55]]}}}}}}        # pairs are [on, off]

Legacy unpaired lists still score: {"on":[0.9,0.85],"off":[0.6,0.55]}
(Welch two-sample uncertainty; pairing is never assumed from list order).
"direction" may be set per proxy, per component, or at top level;
"lower_is_better" flips the sign so a beneficial effect is positive.

A fixed mean difference no longer declares a component load-bearing.
Each proxy reports the effect in the beneficial direction, a 95%
confidence interval for it, and a verdict against the practical
threshold: "load_bearing" only if the whole interval lies above the
threshold, "not_load_bearing" if the whole interval lies below it,
otherwise "inconclusive" -- collect more matched trials. Too few
trials to estimate uncertainty is inconclusive, never a pass.
Report proxies, trial counts, and the day/schedule you ran -- an ablation
without a date and a scoring proxy is a vibe.
Usage: ablation.py --config ablation.json | --selftest
"""
import argparse, json, math, statistics, sys
from pathlib import Path

# Two-sided 95% t critical values by degrees of freedom (1..30), then 1.96.
_T95 = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262,
        2.228, 2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101,
        2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052,
        2.048, 2.045, 2.042]


def _t95(df):
    return _T95[df - 1] if 1 <= df <= 30 else 1.96


def _numbers(xs, what):
    if not isinstance(xs, list) or not xs:
        raise ValueError(f"{what} must be a non-empty list of numbers")
    for x in xs:
        if isinstance(x, bool) or not isinstance(x, (int, float)) \
                or not math.isfinite(x):
            raise ValueError(f"{what} must contain only finite numbers")
    return [float(x) for x in xs]


def _direction(*specs):
    for spec in specs:
        if isinstance(spec, dict) and spec.get("direction") is not None:
            d = spec["direction"]
            if d not in ("higher_is_better", "lower_is_better"):
                raise ValueError("direction must be higher_is_better or "
                                 "lower_is_better")
            return d
    return "higher_is_better"


def _score_proxy(name, trials, threshold, direction):
    sign = 1.0 if direction == "higher_is_better" else -1.0
    if "pairs" in trials or "trials" in trials:
        raw = trials.get("pairs", trials.get("trials"))
        pairs = []
        for item in raw:
            if isinstance(item, dict):
                pair = (item.get("on"), item.get("off"))
            elif isinstance(item, (list, tuple)) and len(item) == 2:
                pair = (item[0], item[1])
            else:
                raise ValueError(f"{name}: each pair must be [on, off] "
                                 "or {\"on\": x, \"off\": y}")
            pairs.append((_numbers([pair[0]], name)[0],
                          _numbers([pair[1]], name)[0]))
        if not pairs:
            raise ValueError(f"{name}: pairs must be non-empty")
        on = [p[0] for p in pairs]
        off = [p[1] for p in pairs]
        diffs = [sign * (a - b) for a, b in pairs]  # beneficial direction
        effect = statistics.mean(diffs)
        n = len(diffs)
        if n >= 2:
            se = statistics.stdev(diffs) / math.sqrt(n)
            half = _t95(n - 1) * se
            ci = [effect - half, effect + half]
        else:
            se, ci = None, None
        result = {"design": "matched_pairs", "n_pairs": n,
                  "n_on": n, "n_off": n}
    elif "on" in trials and "off" in trials:
        on = _numbers(trials["on"], f"{name}.on")
        off = _numbers(trials["off"], f"{name}.off")
        effect = sign * (statistics.mean(on) - statistics.mean(off))
        if len(on) >= 2 and len(off) >= 2:
            v_on = statistics.variance(on) / len(on)
            v_off = statistics.variance(off) / len(off)
            se = math.sqrt(v_on + v_off)
            if se == 0:
                ci = [effect, effect]
            else:
                df = (v_on + v_off) ** 2 / (
                    v_on ** 2 / (len(on) - 1) + v_off ** 2 / (len(off) - 1))
                half = _t95(max(1, int(df))) * se
                ci = [effect - half, effect + half]
        else:
            se, ci = None, None
        result = {"design": "unpaired", "n_on": len(on), "n_off": len(off)}
    else:
        raise ValueError(f"{name}: supply matched 'pairs' or legacy "
                         "'on'/'off' lists")
    if ci is None:
        verdict = "inconclusive"
    elif ci[0] > threshold:
        verdict = "load_bearing"
    elif ci[1] < threshold:
        verdict = "not_load_bearing"
    else:
        verdict = "inconclusive"
    result.update({
        "direction": direction,
        "mean_on": round(statistics.mean(on), 4),
        "mean_off": round(statistics.mean(off), 4),
        "delta": round(statistics.mean(on) - statistics.mean(off), 4),
        "effect_beneficial": round(effect, 4),
        "effect_direction": "beneficial" if effect > 0 else
                            "harmful" if effect < 0 else "none",
        "standard_error": round(se, 4) if se is not None else None,
        "ci95_effect": [round(ci[0], 4), round(ci[1], 4)] if ci else None,
        "threshold": threshold,
        "verdict": verdict,
        "load_bearing": verdict == "load_bearing"})
    return result


def score(cfg):
    if not isinstance(cfg, dict) or not isinstance(cfg.get("components"), dict):
        raise ValueError("config needs a 'components' object")
    threshold = cfg.get("threshold", 0.05)
    if isinstance(threshold, bool) \
            or not isinstance(threshold, (int, float)) \
            or not math.isfinite(threshold):
        raise ValueError("threshold must be a finite number")
    out = {}
    for comp, spec in cfg["components"].items():
        proxies = {}
        for name, trials in spec["proxies"].items():
            proxies[name] = _score_proxy(
                name, trials, threshold,
                _direction(trials, spec, cfg))
        out[comp] = {
            "proxies": proxies,
            "load_bearing_any": any(p["load_bearing"]
                                    for p in proxies.values()),
            "inconclusive_any": any(p["verdict"] == "inconclusive"
                                    for p in proxies.values())}
    return {"threshold": threshold, "components": out}


def selftest():
    strong = [[0.90, 0.60], [0.85, 0.55], [0.92, 0.63], [0.88, 0.58],
              [0.91, 0.61], [0.87, 0.57]]
    r = score({"threshold": 0.05, "components": {
        "scene": {"proxies": {"recall": {"pairs": strong}}},
        "decoration": {"proxies": {"recall": {"on": [0.9], "off": [0.89]}}},
        "noisy": {"proxies": {"recall": {"pairs": [[0.9, 0.6], [0.5, 0.55],
                                                   [0.95, 0.5]]}}},
        "latency": {"proxies": {"ms": {"direction": "lower_is_better",
                                       "pairs": [[100, 160], [105, 158],
                                                 [98, 162], [102, 159],
                                                 [101, 161]]}}}}})
    scene = r["components"]["scene"]["proxies"]["recall"]
    assert scene["verdict"] == "load_bearing" and scene["design"] == "matched_pairs"
    assert r["components"]["scene"]["load_bearing_any"] is True
    # One trial each: a mean difference alone declares nothing.
    deco = r["components"]["decoration"]["proxies"]["recall"]
    assert deco["verdict"] == "inconclusive" and deco["load_bearing"] is False
    assert r["components"]["decoration"]["inconclusive_any"] is True
    # A large but noisy mean difference is inconclusive, not load-bearing.
    assert r["components"]["noisy"]["proxies"]["recall"]["verdict"] \
        == "inconclusive"
    # Direction: lower latency with the component on is beneficial.
    lat = r["components"]["latency"]["proxies"]["ms"]
    assert lat["delta"] < 0 and lat["effect_beneficial"] > 0
    assert lat["effect_direction"] == "beneficial"
    print("ablation selftest PASS")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if not a.config:
        ap.error("--config required (or --selftest)")
    try:
        result = score(json.loads(Path(a.config).read_text()))
    except (ValueError, KeyError, TypeError) as e:
        print(f"INVALID CONFIG: {e}")
        sys.exit(2)
    print(json.dumps(result, indent=2))
