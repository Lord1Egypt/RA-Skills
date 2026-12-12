#!/usr/bin/env python3
"""Staircase-wit replay: blinded retrospective backtest of a self-surrogate.

Synthetic thought does not require present input -- but wit after the fact is
evidence only if it could not peek. At every checkpoint, only data timestamped
at/before the cutoff inform features, training, and baselines. A deliberate
leakage test runs every time. Predictions concern the AGENT's own variables,
never a person's behavior.

Input samples JSONL: {"ts":"...","values":[0.4,0.6]}   (your slow variables)
Input events  JSONL: {"ts":"...","kind":"research_done"} (optional)
Variants: clock-only vs clock+events, kernel regression, chronological split.
Report: MAE vs training-mean baseline, overall and by distance stratum
(interior/edge/exterior -- the hull knowing where it is ignorant).
Usage: replay.py --samples s.jsonl [--events e.jsonl] | --demo | --selftest
"""
import argparse, json, math, random, statistics, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

def ts(s): return datetime.fromisoformat(s.replace("Z", "+00:00"))

def past_only(events, cutoff):
    assert all(events[i][0] <= events[i + 1][0] for i in range(len(events) - 1)), \
        "events not monotonic"
    return [(t, k) for t, k in events if t <= cutoff]

def leakage_test():
    cut = datetime(2026, 1, 1, tzinfo=timezone.utc)
    ev = [(cut - timedelta(hours=1), "a"), (cut + timedelta(hours=1), "FUTURE")]
    assert [k for _, k in past_only(ev, cut)] == ["a"], "LEAKAGE: future passed guard"
    return "PASS (future event injected, excluded by guard)"

def clock(dt):
    f = (dt.hour * 3600 + dt.minute * 60 + dt.second) / 86400
    return [math.sin(2 * math.pi * f), math.cos(2 * math.pi * f), f]

def event_feats(dt, events, kinds):
    past = past_only(events, dt)
    hrs = min((dt - past[-1][0]).total_seconds() / 3600, 72) if past else 72
    day = [k for t, k in past if (dt - t).total_seconds() <= 24 * 3600]
    return [math.log1p(hrs), float(len(day))] + [float(day.count(k)) for k in kinds]

def standardize(trainX, X):
    mu = [statistics.mean(c) for c in zip(*trainX)]
    sd = [statistics.pstdev(c) or 1.0 for c in zip(*trainX)]
    return [[(v - mu[i]) / sd[i] for i, v in enumerate(x)] for x in X]

def predict(trainX, trainY, x, k=12):
    ds = sorted((math.dist(x, tx), ty) for tx, ty in zip(trainX, trainY))[:k]
    w = [1 / (0.05 + d * d) for d, _ in ds]; sw = sum(w)
    return [sum(wi * y[j] for wi, (_, y) in zip(w, ds)) / sw
            for j in range(len(trainY[0]))], ds[0][0]

def replay(samples, events=()):
    """samples: [(datetime, [values])] chronological. Returns report dict."""
    samples = sorted(samples); events = sorted(events)
    kinds = sorted({k for _, k in events})
    n_train = max(10, int(len(samples) * 0.7))
    train, test = samples[:n_train], samples[n_train:]
    if not test: raise ValueError("not enough samples for a held-out block")
    baseline = [statistics.mean(c) for c in zip(*[v for _, v in train])]
    base_mae = statistics.mean(abs(v - b) for _, vals in test
                               for v, b in zip(vals, baseline))
    variants = {"clock-only": lambda dt: clock(dt)}
    if events:
        variants["clock+events"] = lambda dt: clock(dt) + event_feats(dt, events, kinds)
    out = {"n_train": len(train), "n_test": len(test),
           "baseline_mae": round(base_mae, 4), "leakage_test": leakage_test(),
           "variants": {}}
    for name, feat in variants.items():
        trainX_raw = [feat(dt) for dt, _ in train]
        trainX = standardize(trainX_raw, trainX_raw)
        testX = standardize(trainX_raw, [feat(dt) for dt, _ in test])
        trainY = [v for _, v in train]
        # distance scale: median nearest-neighbour distance inside train
        nn = [min(math.dist(x, y) for j, y in enumerate(trainX) if j != i)
              for i, x in enumerate(trainX)]
        scale = statistics.median(nn) or 1.0
        rows = []
        for x, (_, actual) in zip(testX, test):
            pred, dist = predict(trainX, trainY, x)
            r = dist / scale
            stratum = "interior" if r <= 1 else "edge" if r <= 2.5 else "exterior"
            rows.append((stratum, statistics.mean(abs(p - a) for p, a in zip(pred, actual))))
        by = {}
        for s in ("interior", "edge", "exterior"):
            vals = [e for st, e in rows if st == s]
            if vals: by[s] = {"n": len(vals), "mae": round(statistics.mean(vals), 4)}
        mae = statistics.mean(e for _, e in rows)
        out["variants"][name] = {"mae": round(mae, 4), "beats_baseline": mae < base_mae,
                                 "by_distance": by}
    return out

def demo_data(n=160, seed=7):
    """Clearly synthetic: a daily rhythm + event bumps + noise."""
    rng = random.Random(seed)
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    samples, events = [], []
    for i in range(n):
        dt = start + timedelta(hours=5 * i)
        bump = 0.15 if i % 17 == 0 else 0.0
        if bump: events.append((dt - timedelta(hours=1), "synthetic_event"))
        v = 0.5 + 0.2 * math.sin(2 * math.pi * dt.hour / 24) + bump + rng.gauss(0, 0.05)
        samples.append((dt, [round(min(1, max(0, v)), 4)]))
    return samples, events

def selftest():
    samples, events = demo_data()
    r = replay(samples, events)
    assert r["leakage_test"].startswith("PASS")
    assert set(r["variants"]) == {"clock-only", "clock+events"}
    for v in r["variants"].values():
        assert v["mae"] > 0 and v["by_distance"]
    print("replay selftest PASS", json.dumps(r["variants"]))
    return 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--samples"); ap.add_argument("--events")
    ap.add_argument("--demo", action="store_true"); ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest: sys.exit(selftest())
    if a.demo:
        samples, events = demo_data()
    elif a.samples:
        samples = [(ts(r["ts"]), r["values"]) for r in
                   (json.loads(l) for l in Path(a.samples).read_text().splitlines() if l.strip())]
        events = [(ts(r["ts"]), r["kind"]) for r in
                  (json.loads(l) for l in Path(a.events).read_text().splitlines() if l.strip())] \
            if a.events else []
    else:
        ap.error("--samples, --demo, or --selftest required")
    print(json.dumps(replay(samples, events), indent=2))
