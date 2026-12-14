#!/usr/bin/env python3
"""Staircase-wit replay: blinded retrospective backtest of a self-surrogate.

Synthetic thought does not require present input -- but wit after the fact is
evidence only if it could not peek. Predictions concern the AGENT's own
variables, never a person's behavior.

What is being estimated: with the default horizon of 0 this is a NOWCAST --
an estimate of the present state at the target time, issued at that time
from strictly earlier data. With --horizon-hours H > 0 it is a FORECAST of
the state H hours after issuance. Either way, forecast issuance and target
time are separate: issuance = target_time - horizon, and only data
timestamped strictly BEFORE issuance may inform features, training,
baselines, or the feature vocabulary. Events at or after issuance (in
particular, events at the target time) are excluded. The event-kind
vocabulary is frozen at the first issuance of the test block; kinds that
appear only later are ignored, not learned from the whole archive. The
target's clock features are retained: the calendar time of a target is
known at issuance, so it is not leakage.

Evaluation is rolling-origin: each test target is predicted from the
samples available before its own issuance. Two baselines are reported --
the training mean and persistence (the last value observed before
issuance), the latter often formidable for slowly changing variables.
An end-to-end leakage invariant runs every time: appending, removing, or
changing anything timestamped at/after issuance must leave the forecast
at that fixed origin unchanged.

Input samples JSONL: {"ts":"...","values":[0.4,0.6]}   (your slow variables)
Input events  JSONL: {"ts":"...","kind":"research_done"} (optional)
Variants: clock-only vs clock+events, kernel regression, chronological split.
Report: MAE vs training-mean and persistence baselines, overall and by
distance stratum (interior/edge/exterior -- the hull knowing where it is
ignorant).
Usage: replay.py --samples s.jsonl [--events e.jsonl] [--horizon-hours H]
       replay.py --demo | --selftest
"""
import argparse, json, math, random, statistics, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def past_only(events, issuance):
    """Events available at issuance: timestamped strictly before it.
    An event at issuance itself is not yet available to the forecaster."""
    assert all(events[i][0] <= events[i + 1][0]
               for i in range(len(events) - 1)), "events not monotonic"
    return [(t, k) for t, k in events if t < issuance]


def leakage_test():
    cut = datetime(2026, 1, 1, tzinfo=timezone.utc)
    ev = [(cut - timedelta(hours=1), "a"), (cut, "AT_ISSUANCE"),
          (cut + timedelta(hours=1), "FUTURE")]
    assert [k for _, k in past_only(ev, cut)] == ["a"], \
        "LEAKAGE: at/after-issuance event passed guard"
    return "PASS (at/after-issuance events injected, excluded by guard)"


def clock(dt):
    f = (dt.hour * 3600 + dt.minute * 60 + dt.second) / 86400
    return [math.sin(2 * math.pi * f), math.cos(2 * math.pi * f), f]


def event_feats(target, events, kinds, issuance=None):
    """Event features as knowable at issuance (default: the target time).
    Only frozen-vocabulary kinds count, in the totals as well as per-kind."""
    issuance = issuance if issuance is not None else target
    past = [(t, k) for t, k in past_only(events, issuance) if k in kinds]
    hrs = min((issuance - past[-1][0]).total_seconds() / 3600, 72) \
        if past else 72
    day = [k for t, k in past
           if (issuance - t).total_seconds() <= 24 * 3600]
    return [math.log1p(hrs), float(len(day))] + \
        [float(day.count(k)) for k in kinds]


def standardize(trainX, X):
    mu = [statistics.mean(c) for c in zip(*trainX)]
    sd = [statistics.pstdev(c) or 1.0 for c in zip(*trainX)]
    return [[(v - mu[i]) / sd[i] for i, v in enumerate(x)] for x in X]


def predict(trainX, trainY, x, k=12):
    ds = sorted(((math.dist(x, tx), ty) for tx, ty in zip(trainX, trainY)),
                key=lambda pair: pair[0])[:k]
    w = [1 / (0.05 + d * d) for d, _ in ds]
    sw = sum(w)
    return [sum(wi * y[j] for wi, (_, y) in zip(w, ds)) / sw
            for j in range(len(trainY[0]))], ds[0][0]


def forecast_at(samples, events, target_time, horizon_s=0.0, kinds=None):
    """One forecast for target_time, issued horizon_s earlier.

    Only samples/events strictly before issuance are used. If kinds is
    None the vocabulary is frozen from events before issuance; replay()
    passes a vocabulary frozen at the first test issuance instead.
    Returns predictions and baselines (not errors: the actual is not
    an input, so it cannot leak)."""
    if horizon_s < 0:
        raise ValueError("horizon_s must be >= 0")
    samples, events = sorted(samples), sorted(events)
    issuance = target_time - timedelta(seconds=horizon_s)
    if kinds is None:
        kinds = sorted({k for t, k in events if t < issuance})
    train = [(t, v) for t, v in samples if t < issuance]
    if len(train) < 2:
        raise ValueError("not enough samples before issuance to train")
    variants = {"clock-only": lambda dt: clock(dt)}
    if events:
        variants["clock+events"] = lambda dt: clock(dt) + event_feats(
            dt, events, kinds,
            issuance=dt - timedelta(seconds=horizon_s))
    out = {"target_time": target_time.isoformat(),
           "issuance_time": issuance.isoformat(), "horizon_s": horizon_s,
           "n_train": len(train), "feature_vocabulary": list(kinds),
           "baseline_training_mean":
               [statistics.mean(c) for c in zip(*[v for _, v in train])],
           "baseline_persistence": list(train[-1][1]),
           "variants": {}}
    for name, feat in variants.items():
        trainX_raw = [feat(t) for t, _ in train]
        trainX = standardize(trainX_raw, trainX_raw)
        x = standardize(trainX_raw, [feat(target_time)])[0]
        pred, dist = predict(trainX, [v for _, v in train], x)
        nn = [min(math.dist(a, b) for j, b in enumerate(trainX) if j != i)
              for i, a in enumerate(trainX)]
        scale = statistics.median(nn) or 1.0
        r = dist / scale
        out["variants"][name] = {
            "prediction": pred, "distance_ratio": r,
            "stratum": "interior" if r <= 1 else
                       "edge" if r <= 2.5 else "exterior"}
    return out


def leakage_invariant_test(samples, events, horizon_s=0.0, target_time=None):
    """End-to-end invariant: mutate everything at/after issuance --
    append, remove, and change post-issuance samples and events,
    including a brand-new event kind -- and require the forecast at the
    fixed origin to be bit-identical."""
    samples, events = sorted(samples), sorted(events)
    if target_time is None:
        target_time = samples[max(10, int(len(samples) * 0.7))][0]
    issuance = target_time - timedelta(seconds=horizon_s)
    base = forecast_at(samples, events, target_time, horizon_s)
    mutated_samples = [(t, v) for t, v in samples if t < issuance] + [
        (issuance, [999.0] * len(samples[0][1])),
        (target_time, [-999.0] * len(samples[0][1])),
        (target_time + timedelta(days=1), [123.0] * len(samples[0][1]))]
    mutated_events = [(t, k) for t, k in events if t < issuance] + [
        (issuance, "POST_ISSUANCE_NEW_KIND"),
        (target_time, "AT_TARGET"),
        (target_time + timedelta(hours=1), "FUTURE")]
    mutated = forecast_at(mutated_samples, mutated_events,
                          target_time, horizon_s)
    assert mutated == base, \
        "LEAKAGE: post-issuance data changed the forecast"
    return "PASS (post-issuance data appended/changed/removed; " \
           "forecast unchanged)"


def replay(samples, events=(), horizon_s=0.0):
    """samples: [(datetime, [values])]. Rolling-origin backtest report."""
    samples, events = sorted(samples), sorted(events)
    n_train = max(10, int(len(samples) * 0.7))
    test = samples[n_train:]
    if not test:
        raise ValueError("not enough samples for a held-out block")
    first_issuance = test[0][0] - timedelta(seconds=horizon_s)
    # Vocabulary frozen at training time (first issuance), never from
    # the whole archive.
    kinds = sorted({k for t, k in events if t < first_issuance})
    rows = {name: [] for name in
            (["clock-only", "clock+events"] if events else ["clock-only"])}
    base_errs, persist_errs = [], []
    for target_time, actual in test:
        f = forecast_at(samples, events, target_time, horizon_s, kinds=kinds)
        base_errs.append(statistics.mean(
            abs(a - b) for a, b in zip(actual, f["baseline_training_mean"])))
        persist_errs.append(statistics.mean(
            abs(a - b) for a, b in zip(actual, f["baseline_persistence"])))
        for name, v in f["variants"].items():
            err = statistics.mean(abs(p - a)
                                  for p, a in zip(v["prediction"], actual))
            rows[name].append((v["stratum"], err))
    base_mae = statistics.mean(base_errs)
    persist_mae = statistics.mean(persist_errs)
    out = {"n_train": n_train, "n_test": len(test), "horizon_s": horizon_s,
           "mode": "nowcast (present-state estimate; horizon 0)"
                   if horizon_s == 0 else
                   f"forecast (future state; horizon {horizon_s:.0f}s)",
           "feature_vocabulary": kinds,
           "vocabulary_frozen_at": first_issuance.isoformat(),
           "baseline_mae": round(base_mae, 4),
           "persistence_mae": round(persist_mae, 4),
           "leakage_test": leakage_test(),
           "leakage_invariant_test":
               leakage_invariant_test(samples, events, horizon_s),
           "variants": {}}
    for name, variant_rows in rows.items():
        by = {}
        for s in ("interior", "edge", "exterior"):
            vals = [e for st, e in variant_rows if st == s]
            if vals:
                by[s] = {"n": len(vals), "mae": round(statistics.mean(vals), 4)}
        mae = statistics.mean(e for _, e in variant_rows)
        out["variants"][name] = {
            "mae": round(mae, 4), "beats_baseline": mae < base_mae,
            "beats_persistence": mae < persist_mae, "by_distance": by}
    return out


def demo_data(n=160, seed=7):
    """Clearly synthetic: a daily rhythm + event bumps + noise."""
    rng = random.Random(seed)
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    samples, events = [], []
    for i in range(n):
        dt = start + timedelta(hours=5 * i)
        bump = 0.15 if i % 17 == 0 else 0.0
        if bump:
            events.append((dt - timedelta(hours=1), "synthetic_event"))
        v = 0.5 + 0.2 * math.sin(2 * math.pi * dt.hour / 24) + bump \
            + rng.gauss(0, 0.05)
        samples.append((dt, [round(min(1, max(0, v)), 4)]))
    return samples, events


def selftest():
    samples, events = demo_data()
    r = replay(samples, events)
    assert r["leakage_test"].startswith("PASS")
    assert r["leakage_invariant_test"].startswith("PASS")
    assert set(r["variants"]) == {"clock-only", "clock+events"}
    assert r["persistence_mae"] > 0 and r["baseline_mae"] > 0
    for v in r["variants"].values():
        assert v["mae"] > 0 and v["by_distance"]
        assert "beats_persistence" in v
    # An event exactly at the target time must not move the forecast.
    target = samples[120][0]
    plain = forecast_at(samples, events, target)
    spiked = forecast_at(samples, events + [(target, "synthetic_event")],
                         target)
    assert plain == spiked
    # Vocabulary is frozen at first issuance: a kind appearing only in
    # the test block is not learned from the archive.
    late = events + [(samples[-1][0] - timedelta(hours=1), "late_kind")]
    assert replay(samples, late)["feature_vocabulary"] == ["synthetic_event"]
    # A positive horizon forecasts: issuance precedes target.
    f = forecast_at(samples, events, target, horizon_s=5 * 3600)
    assert f["issuance_time"] < f["target_time"]
    print("replay selftest PASS", json.dumps(r["variants"]))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--samples")
    ap.add_argument("--events")
    ap.add_argument("--horizon-hours", type=float, default=0.0)
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.demo:
        samples, events = demo_data()
    elif a.samples:
        samples = [(ts(r["ts"]), r["values"]) for r in
                   (json.loads(l) for l in
                    Path(a.samples).read_text().splitlines() if l.strip())]
        events = [(ts(r["ts"]), r["kind"]) for r in
                  (json.loads(l) for l in
                   Path(a.events).read_text().splitlines() if l.strip())] \
            if a.events else []
    else:
        ap.error("--samples, --demo, or --selftest required")
    print(json.dumps(replay(samples, events,
                            horizon_s=a.horizon_hours * 3600), indent=2))
