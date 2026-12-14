#!/usr/bin/env python3
"""Plain assert-based tests for the seeing-somebody instruments.

Stdlib only, synthetic data only. Run cold from anywhere:
    python3 tests/test_instruments.py
Exit 1 if any test fails; prints exact pass/fail counts.
"""
import importlib.util
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
INSTRUMENTS = HERE.parent / "instruments"


def load(name):
    spec = importlib.util.spec_from_file_location(
        name, INSTRUMENTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


calibration = load("calibration")
fold_mod = load("fold")
consult_log = load("consult_log")
replay_mod = load("replay")
ablation = load("ablation")
tripwires = load("tripwires")

NOW = datetime(2026, 1, 2, tzinfo=timezone.utc)


# --- calibration: invalid records, strict mode, dilution -------------------

def test_calibration_legacy_metrics_unchanged():
    r = calibration.score({"plans": [{"done": True}, {"done": False}],
                           "claims": [{"verdict": "agree"}] * 4
                           + [{"verdict": "unscorable"}]})
    assert r["plan_to_deed_closure"] == 0.5
    assert r["agree"] == 4 and r["unscorable_share"] == 0.2
    assert r["unscorable_tripwire"] is False and r["invalid_records"] == 0
    assert r["probabilistic"]["n_forecasts"] == 0
    assert r["probabilistic"]["brier"] is None


def test_calibration_invalid_verdicts_do_not_dilute_unscorable():
    r = calibration.score({"claims": [{"verdict": "unscorable"}]
                           + [{"verdict": "agree"}]
                           + [{"verdict": "bogus"}] * 98})
    assert r["unscorable_share"] == 0.5  # not 1/100
    assert r["invalid_verdicts"] == 98 and r["strict_failure"] is True


def test_calibration_pending_and_abstained_do_not_dilute():
    claims = [{"verdict": "unscorable"}, {"verdict": "agree"}] \
        + [{"confidence": 0.7, "outcome": None}] * 10 \
        + [{"abstained": True}] * 5
    r = calibration.score({"claims": claims})
    assert r["unscorable_share"] == 0.5
    assert r["unscorable_denominator"] == 2
    assert r["probabilistic"]["abstention"]["n"] == 5


def test_calibration_invalid_probabilistic_fields_rejected():
    bad = [{"confidence": -0.1, "outcome": True},
           {"confidence": True, "outcome": True},
           {"confidence": 0.5, "baseline_probability": 2, "outcome": True},
           {"confidence": 0.5, "outcome": "yes"},
           {"confidence": 0.5, "forecast_time": "not-a-time"},
           {"confidence": 0.5, "forecast_time": "2026-01-02T00:00:00Z",
            "checkpoint": "2026-01-01T00:00:00Z"},
           {"confidence": 0.5, "familiarity": "sort-of"},
           {"verdict": "agree", "confidence": 7}]
    r = calibration.score({"claims": bad})
    assert r["invalid_records"] == len(bad)
    assert r["probabilistic"]["n_scored"] == 0 and r["agree"] == 0


def test_calibration_brier_baseline_skill_bands_discrimination():
    claims = [
        {"confidence": 0.95, "baseline_probability": 0.5, "outcome": True,
         "familiarity": "familiar"},
        {"confidence": 0.85, "baseline_probability": 0.5, "outcome": True,
         "familiarity": "familiar"},
        {"confidence": 0.65, "baseline_probability": 0.5, "outcome": False,
         "familiarity": "unfamiliar"},
        {"confidence": 0.55, "baseline_probability": 0.5, "outcome": False,
         "familiarity": "unfamiliar"},
        {"confidence": 0.75, "outcome": None}]  # pending, no baseline
    p = calibration.score({"claims": claims})["probabilistic"]
    expected = ((0.05) ** 2 + (0.15) ** 2 + (0.65) ** 2 + (0.55) ** 2) / 4
    assert p["brier"] == round(expected, 4)
    assert p["baseline"] == {"n": 4, "brier": 0.25,
                             "forecast_brier_on_same_subset": p["brier"]}
    assert p["brier_skill_vs_baseline"] == round(1 - expected / 0.25, 4)
    bands = {b["band"]: b for b in p["confidence_bands"]}
    assert bands["0.9-1.0"] == {"band": "0.9-1.0", "n": 1,
                                "mean_confidence": 0.95, "observed_rate": 1.0}
    assert bands["0.5-0.7"]["n"] == 2
    assert bands["0.5-0.7"]["observed_rate"] == 0.0
    assert p["discrimination"]["auc_confidence_vs_outcome"] == 1.0
    assert p["discrimination"]["mean_confidence_outcome_true"] == 0.9
    assert p["discrimination"]["mean_confidence_outcome_false"] == 0.6
    assert p["familiarity"]["familiar"]["observed_rate"] == 1.0
    assert p["familiarity"]["unfamiliar"]["n_scored"] == 2
    assert p["n_pending"] == 1


def test_calibration_confidence_without_discrimination():
    # Same accuracy, useless confidence: AUC 0.5, Brier worse than baseline.
    claims = [{"confidence": 0.99, "baseline_probability": 0.7,
               "outcome": y} for y in (True, True, False)]
    p = calibration.score({"claims": claims})["probabilistic"]
    assert p["discrimination"]["auc_confidence_vs_outcome"] == 0.5
    assert p["brier"] > p["baseline"]["brier"]
    assert p["brier_skill_vs_baseline"] < 0


def test_calibration_strict_cli_fails_on_invalid():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "cal.json"
        path.write_text(json.dumps(
            {"claims": [{"verdict": "agree"}, {"verdict": "bogus"}]}))
        cmd = [sys.executable, str(INSTRUMENTS / "calibration.py"),
               "--input", str(path)]
        assert subprocess.run(cmd, capture_output=True).returncode == 0
        strict = subprocess.run(cmd + ["--strict"], capture_output=True,
                                text=True)
        assert strict.returncode == 1 and "INVALID" in strict.stdout


# --- fold: continuity, observation timestamps, ledger union ----------------

def _fold_dir(d, cfg, files):
    d = Path(d)
    for name, content in files.items():
        (d / name).write_text(content)
    (d / "cfg.json").write_text(json.dumps(cfg))
    return d / "cfg.json"


def test_fold_missing_previous_fold_impairs():
    with tempfile.TemporaryDirectory() as d:
        cfg = _fold_dir(d, {"systems": [{"name": "s", "path": "s.md",
                                         "max_age_s": 10 ** 9}],
                            "previous_fold": "prev.json"},
                        {"s.md": "synthetic"})
        r = fold_mod.fold(cfg, now=NOW)
        assert r["overall"] == "impaired"
        assert "previous-fold-missing" in r["impaired"]
        assert r["continuity"] == "missing"


def test_fold_first_boot_declared_is_whole():
    with tempfile.TemporaryDirectory() as d:
        cfg = _fold_dir(d, {"systems": [{"name": "s", "path": "s.md",
                                         "max_age_s": 10 ** 9}],
                            "previous_fold": "prev.json",
                            "first_boot": True},
                        {"s.md": "synthetic"})
        r = fold_mod.fold(cfg, now=NOW)
        assert r["continuity"] == "first-boot-declared"
        assert "previous-fold-missing" not in r["impaired"]


def test_fold_stale_observation_fresh_mtime_is_impaired():
    with tempfile.TemporaryDirectory() as d:
        cfg = _fold_dir(d, {"systems": [{"name": "s", "path": "s.json",
                                         "max_age_s": 300}]},
                        {"s.json": json.dumps(
                            {"observed_at": "2026-01-01T00:00:00+00:00"})})
        r = fold_mod.fold(cfg, now=NOW)
        assert r["systems"][0]["alive"] is False
        assert r["systems"][0]["freshness_source"] == "observation_timestamp"
        assert r["overall"] == "impaired"


def test_fold_fresh_observation_is_alive_and_marked():
    with tempfile.TemporaryDirectory() as d:
        cfg = _fold_dir(d, {"systems": [{"name": "s", "path": "s.json",
                                         "max_age_s": 300,
                                         "timestamp_field": "meta.observed_at"}]},
                        {"s.json": json.dumps({"meta": {
                            "observed_at": "2026-01-01T23:59:00+00:00"}})})
        r = fold_mod.fold(cfg, now=NOW)
        assert r["systems"][0]["alive"] is True
        assert r["systems"][0]["output_age_s"] == 60
        assert r["overall"] == "whole"


def test_fold_invalid_observation_timestamp_impairs():
    for raw in ("not-a-time", "2026-01-01T23:59:00",  # naive: no timezone
                "2027-01-01T00:00:00+00:00"):        # implausible future
        with tempfile.TemporaryDirectory() as d:
            cfg = _fold_dir(d, {"systems": [{"name": "s", "path": "s.json",
                                             "max_age_s": 10 ** 9}]},
                            {"s.json": json.dumps({"observed_at": raw})})
            r = fold_mod.fold(cfg, now=NOW)
            assert r["systems"][0]["alive"] is False, raw


def test_fold_configured_timestamp_missing_impairs_no_mtime_rescue():
    with tempfile.TemporaryDirectory() as d:
        cfg = _fold_dir(d, {"systems": [{"name": "s", "path": "s.json",
                                         "max_age_s": 10 ** 9,
                                         "timestamp_field": "observed_at"}]},
                        {"s.json": json.dumps({"value": 1})})
        r = fold_mod.fold(cfg, now=NOW)
        assert r["systems"][0]["alive"] is False
        assert r["systems"][0]["freshness_source"] == \
            "observation_timestamp_invalid"


def test_fold_mtime_fallback_is_explicitly_marked():
    with tempfile.TemporaryDirectory() as d:
        cfg = _fold_dir(d, {"systems": [{"name": "s", "path": "s.md",
                                         "max_age_s": 10 ** 9}]},
                        {"s.md": "synthetic, no timestamp"})
        r = fold_mod.fold(cfg, now=NOW)
        assert r["systems"][0]["freshness_source"] == "file_mtime_fallback"
        assert "not observation time" in r["systems"][0]["freshness_detail"]
        # ...and requiring an observation timestamp makes it impair.
        cfg = _fold_dir(d, {"systems": [{"name": "s", "path": "s.md",
                                         "max_age_s": 10 ** 9,
                                         "require_observation_timestamp": True}]},
                        {"s.md": "synthetic, no timestamp"})
        assert fold_mod.fold(cfg, now=NOW)["overall"] == "impaired"


def test_fold_text_observed_at_line():
    with tempfile.TemporaryDirectory() as d:
        cfg = _fold_dir(d, {"systems": [{"name": "s", "path": "s.md",
                                         "max_age_s": 300}]},
                        {"s.md": "observed_at: 2026-01-01T00:00:00+00:00\n"})
        r = fold_mod.fold(cfg, now=NOW)
        assert r["systems"][0]["alive"] is False
        assert r["systems"][0]["freshness_source"] == "observation_timestamp"


def test_fold_ledger_union_includes_ledger_only_systems():
    with tempfile.TemporaryDirectory() as d:
        cfg = _fold_dir(d, {"systems": [{"name": "s", "path": "s.md",
                                         "max_age_s": 10 ** 9}]},
                        {"s.md": "synthetic",
                         "ev.jsonl": json.dumps(
                             {"system": "s", "event": "restart",
                              "ts": "2026-01-01T00:00:00+00:00"}),
                         "counts.json": json.dumps({"s": 1, "ghost": 3})})
        r = fold_mod.fold(cfg, Path(d) / "ev.jsonl", Path(d) / "counts.json",
                          now=NOW)
        agree = r["diagnose_ledger_agreement"]
        assert agree["agree"] is False
        assert agree["disagreements"]["ghost"] == {
            "inferred": 0, "inferred_present": False,
            "ledger": 3, "ledger_present": True}
        # Inferred-only system also disagrees (ledger absent != zero).
        (Path(d) / "counts.json").write_text(json.dumps({"ghost": 0}))
        r = fold_mod.fold(cfg, Path(d) / "ev.jsonl", Path(d) / "counts.json",
                          now=NOW)
        assert "s" in r["diagnose_ledger_agreement"]["disagreements"]
        assert "ghost" not in r["diagnose_ledger_agreement"]["disagreements"]


# --- consult_log: independent field validation ------------------------------

def test_consult_log_fields_validated_independently():
    base = {"variable": "x", "displacement": 0.1, "changed": "y"}
    assert consult_log.validate_entry({**base, "rank": "high"}) == []
    assert consult_log.validate_entry({**base, "direction": "up"}) == []
    assert consult_log.validate_entry(
        {**base, "direction": "up", "rank": "high"}) == []
    # Valid rank must not carry invalid direction, and vice versa.
    assert consult_log.validate_entry(
        {**base, "direction": "steady", "rank": "high"})
    assert consult_log.validate_entry(
        {**base, "direction": "up", "rank": "middle"})
    assert consult_log.validate_entry(base)  # neither supplied
    assert consult_log.validate_entry(
        {**base, "direction": "up", "displacement": float("nan")})
    assert consult_log.validate_entry(
        {**base, "direction": "up", "displacement": True})


# --- replay: issuance/target, vocabulary freeze, invariant, persistence -----

def test_replay_excludes_events_at_and_after_target():
    samples, events = replay_mod.demo_data()
    target = samples[120][0]
    plain = replay_mod.forecast_at(samples, events, target)
    for when in (target, target + timedelta(hours=1)):
        spiked = replay_mod.forecast_at(
            samples, events + [(when, "synthetic_event")], target)
        assert spiked == plain


def test_replay_excludes_events_at_and_after_issuance_with_horizon():
    samples, events = replay_mod.demo_data()
    target = samples[120][0]
    horizon = 10 * 3600
    issuance = target - timedelta(seconds=horizon)
    plain = replay_mod.forecast_at(samples, events, target, horizon)
    # Event after issuance but before target is still post-issuance.
    spiked = replay_mod.forecast_at(
        samples, events + [(issuance + timedelta(hours=1),
                            "synthetic_event")], target, horizon)
    assert spiked == plain
    assert plain["issuance_time"] == issuance.isoformat()


def test_replay_leakage_invariant_end_to_end():
    samples, events = replay_mod.demo_data()
    assert replay_mod.leakage_invariant_test(samples, events) \
        .startswith("PASS")
    assert replay_mod.leakage_invariant_test(
        samples, events, horizon_s=5 * 3600).startswith("PASS")


def test_replay_vocabulary_frozen_at_training_time():
    samples, events = replay_mod.demo_data()
    late = events + [(samples[-1][0] - timedelta(hours=1), "late_kind"),
                     (samples[-1][0] - timedelta(hours=2), "another_late")]
    r = replay_mod.replay(samples, late)
    assert r["feature_vocabulary"] == ["synthetic_event"]
    assert "late_kind" not in r["feature_vocabulary"]


def test_replay_persistence_baseline_reported():
    samples, events = replay_mod.demo_data()
    r = replay_mod.replay(samples, events)
    assert r["persistence_mae"] > 0 and r["baseline_mae"] > 0
    for v in r["variants"].values():
        assert isinstance(v["beats_persistence"], bool)
    # Persistence is the last value strictly before issuance.
    target = samples[120][0]
    f = replay_mod.forecast_at(samples, events, target)
    assert f["baseline_persistence"] == samples[119][1]


def test_replay_mode_nowcast_vs_forecast():
    samples, events = replay_mod.demo_data()
    assert "nowcast" in replay_mod.replay(samples, events)["mode"]
    assert "forecast" in replay_mod.replay(
        samples, events, horizon_s=3600)["mode"]


# --- ablation: matched, direction, uncertainty, inconclusive ----------------

def _ablation_cfg(proxy, threshold=0.05):
    return {"threshold": threshold,
            "components": {"c": {"proxies": {"p": proxy}}}}


def test_ablation_matched_strong_effect_load_bearing():
    pairs = [[0.90, 0.60], [0.85, 0.55], [0.92, 0.63], [0.88, 0.58],
             [0.91, 0.61], [0.87, 0.57]]
    p = ablation.score(_ablation_cfg({"pairs": pairs})) \
        ["components"]["c"]["proxies"]["p"]
    assert p["design"] == "matched_pairs" and p["n_pairs"] == 6
    assert p["verdict"] == "load_bearing" and p["load_bearing"] is True
    assert p["ci95_effect"][0] > 0.05


def test_ablation_small_sample_inconclusive_not_load_bearing():
    # The old rule declared this load-bearing on the mean difference.
    p = ablation.score(_ablation_cfg({"on": [0.9, 0.85],
                                      "off": [0.6, 0.55]})) \
        ["components"]["c"]["proxies"]["p"]
    assert p["delta"] == 0.3 and p["verdict"] == "inconclusive"
    assert p["load_bearing"] is False and p["ci95_effect"] is not None


def test_ablation_noisy_matched_inconclusive():
    p = ablation.score(_ablation_cfg(
        {"pairs": [[0.9, 0.6], [0.5, 0.55], [0.95, 0.5]]})) \
        ["components"]["c"]["proxies"]["p"]
    assert p["verdict"] == "inconclusive"


def test_ablation_clearly_below_threshold_not_load_bearing():
    pairs = [[0.60, 0.59], [0.61, 0.60], [0.59, 0.585], [0.605, 0.595],
             [0.60, 0.59], [0.615, 0.605]]
    p = ablation.score(_ablation_cfg({"pairs": pairs})) \
        ["components"]["c"]["proxies"]["p"]
    assert p["verdict"] == "not_load_bearing"
    assert p["ci95_effect"][1] < 0.05


def test_ablation_direction_lower_is_better_and_harmful():
    pairs = [[100, 160], [105, 158], [98, 162], [102, 159], [101, 161]]
    p = ablation.score(_ablation_cfg(
        {"direction": "lower_is_better", "pairs": pairs})) \
        ["components"]["c"]["proxies"]["p"]
    assert p["delta"] < 0 and p["effect_beneficial"] > 0
    assert p["effect_direction"] == "beneficial"
    harmful = ablation.score(_ablation_cfg(
        {"pairs": [[0.5, 0.8], [0.52, 0.81], [0.49, 0.79],
                   [0.51, 0.8], [0.5, 0.82]]})) \
        ["components"]["c"]["proxies"]["p"]
    assert harmful["effect_direction"] == "harmful"
    assert harmful["verdict"] == "not_load_bearing"


def test_ablation_invalid_input_rejected():
    for proxy in ({"pairs": []}, {"pairs": [[0.9]]},
                  {"on": [0.9, "x"], "off": [0.5, 0.4]},
                  {"direction": "sideways", "pairs": [[1, 0], [1, 0]]},
                  {"neither": [1]}):
        try:
            ablation.score(_ablation_cfg(proxy))
        except ValueError:
            continue
        raise AssertionError(f"accepted invalid proxy {proxy}")


# --- tripwires: ledger subject schema ----------------------------------------

def test_tripwires_ledger_subjects_jsonl():
    with tempfile.TemporaryDirectory() as d:
        good = Path(d) / "good.jsonl"
        good.write_text(json.dumps({"subject": {"kind": "agent"}}) + "\n"
                        + json.dumps({"subject_kind": "self"}) + "\n")
        ok, detail = tripwires.check_ledger_subjects(good)
        assert ok, detail
        for entries in ([{"subject": {"kind": "person"}}],
                        [{"subject_kind": "human"}],
                        [{"claim": "no subject at all"}],
                        [{"subject": {"kind": "agent"}}, {"claim": "x"}]):
            bad = Path(d) / "bad.jsonl"
            bad.write_text("\n".join(json.dumps(e) for e in entries))
            ok, detail = tripwires.check_ledger_subjects(bad)
            assert not ok, entries


def test_tripwires_ledger_subjects_markdown():
    with tempfile.TemporaryDirectory() as d:
        md = Path(d) / "ledger.md"
        md.write_text("| # | Subject | Prediction |\n|---|---|---|\n"
                      "| 1 | agent | synthetic |\n")
        assert tripwires.check_ledger_subjects(md)[0]
        md.write_text("| # | Subject | Prediction |\n|---|---|---|\n"
                      "| 1 | person | synthetic |\n")
        assert not tripwires.check_ledger_subjects(md)[0]
        md.write_text("| # | Prediction |\n|---|---|\n| 1 | synthetic |\n")
        ok, detail = tripwires.check_ledger_subjects(md)
        assert not ok and "Subject" in detail
        md.write_text("| # | Subject | Prediction |\n|---|---|---|\n"
                      "| 1 |  | synthetic |\n")
        assert not tripwires.check_ledger_subjects(md)[0]


def test_tripwires_wording_check_retained_as_secondary():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "ledger.md").write_text("I predict that she will synthetic.")
        (d / "t.json").write_text(json.dumps({"checks": [
            {"name": "wording", "type": "no_pattern", "path": "ledger.md",
             "pattern": r"(?i)predict(s|ion)? (that )?(she|he|they) will"}]}))
        r = tripwires.run(d / "t.json")
        assert r[0]["pass"] is False and "secondary" in r[0]["detail"]


if __name__ == "__main__":
    tests = [(name, fn) for name, fn in sorted(globals().items())
             if name.startswith("test_") and callable(fn)]
    failed = []
    for name, fn in tests:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception as e:
            failed.append(name)
            print(f"FAIL  {name}: {type(e).__name__}: {e}")
    print(f"{len(tests) - len(failed)}/{len(tests)} tests pass")
    sys.exit(1 if failed else 0)
