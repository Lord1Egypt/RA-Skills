#!/usr/bin/env python3
"""Calibration scorer: plan-to-deed closure, verdicts, and probabilities.

Legacy input JSON: {"plans":[{"id":"p1","done":true}],
 "claims":[{"id":"c1","verdict":"agree|disagree|unscorable"}]}

A claim may additionally (or instead) be a prospective probabilistic
forecast about the AGENT's own conduct/regime:

 {"id":"c2","claim":"I will finish the scheduled review by its deadline.",
  "confidence":0.78,            # probability the stated claim comes true
  "baseline_probability":0.61,  # probability a stated baseline assigns
  "forecast_time":"2026-01-01T09:00:00Z",
  "checkpoint":"2026-01-02T09:00:00Z",
  "outcome_definition":"A completed review exists in the register.",
  "outcome":null,               # true/false (or 1/0) once decided; null=pending
  "evidence":null,              # what decided it, once known
  "familiarity":"familiar",     # or "unfamiliar" (optional)
  "abstained":false}            # true = deliberately no forecast made

All probabilistic fields are optional; records without them score under
the legacy verdict metrics exactly as before, reported separately from
the probabilistic section. Invalid records (bad verdict, probability
outside [0,1], malformed or out-of-order timestamps, bad outcome, ...)
are rejected BEFORE scoring: they enter no denominator, so they cannot
dilute the unscorable share, and --strict fails on any of them.
Unscorable share is computed over valid verdict-bearing claims only
(pending/abstained/probabilistic-only claims do not dilute it either);
>20% unscorable trips the wire. Unscorable is counted, never reclassified.

Probabilistic metrics: Brier score, the baseline's own Brier score on
the same subset, Brier skill vs that baseline, observed outcome rate
within confidence bands, discrimination (AUC of confidence vs outcome,
plus mean confidence when the claim came true vs when it did not),
abstention and unscorable rates, and a familiar/unfamiliar split.

Usage: calibration.py --input cal.json [--strict] | --selftest
"""
import argparse, json, math, sys
from datetime import datetime
from pathlib import Path

UNSCORABLE_LIMIT = 0.20
VERDICTS = ("agree", "disagree", "unscorable")
BANDS = [(0.0, 0.5), (0.5, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.0)]


def _is_prob(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) \
        and math.isfinite(x) and 0.0 <= x <= 1.0


def _parse_ts(s):
    if not isinstance(s, str):
        raise ValueError("timestamp must be a string")
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def validate_claim(c):
    """Return a list of validation errors for one claim record ([] = valid)."""
    if not isinstance(c, dict):
        return ["claim record must be an object"]
    errs = []
    if "verdict" in c and c["verdict"] not in VERDICTS:
        errs.append(f"invalid verdict {c['verdict']!r} "
                    f"(expected one of {', '.join(VERDICTS)})")
    for field in ("confidence", "baseline_probability"):
        if c.get(field) is not None and not _is_prob(c[field]):
            errs.append(f"{field} must be a number in [0,1]")
    times = {}
    for field in ("forecast_time", "checkpoint"):
        if c.get(field) is not None:
            try:
                times[field] = _parse_ts(c[field])
            except ValueError:
                errs.append(f"{field} must be an ISO-8601 timestamp")
    if len(times) == 2:
        try:
            if times["checkpoint"] < times["forecast_time"]:
                errs.append("checkpoint is before forecast_time")
        except TypeError:
            errs.append("forecast_time and checkpoint must both carry a "
                        "timezone or both omit it")
    if c.get("outcome") is not None and c["outcome"] not in (True, False, 0, 1):
        errs.append("outcome must be true, false, 1, 0, or null (pending)")
    for field in ("claim", "outcome_definition", "evidence"):
        if c.get(field) is not None and not isinstance(c[field], str):
            errs.append(f"{field} must be a string or null")
    if c.get("familiarity") is not None \
            and c["familiarity"] not in ("familiar", "unfamiliar"):
        errs.append("familiarity must be 'familiar' or 'unfamiliar'")
    if "familiar" in c and not isinstance(c["familiar"], bool):
        errs.append("familiar must be true or false")
    if "abstained" in c and not isinstance(c["abstained"], bool):
        errs.append("abstained must be true or false")
    if "verdict" not in c and c.get("confidence") is None \
            and not c.get("abstained"):
        errs.append("claim needs a verdict, a confidence, or abstained=true")
    return errs


def _familiarity(c):
    if c.get("familiarity") in ("familiar", "unfamiliar"):
        return c["familiarity"]
    if isinstance(c.get("familiar"), bool):
        return "familiar" if c["familiar"] else "unfamiliar"
    ctx = c.get("context")
    if isinstance(ctx, str) and ctx.strip().lower() in ("familiar", "unfamiliar"):
        return ctx.strip().lower()
    return "unknown"


def _auc(pairs):
    """Mann-Whitney AUC: P(confidence higher when outcome true), ties = 1/2.
    pairs: [(confidence, outcome_bool)]. None if only one outcome class."""
    pos = [p for p, y in pairs if y]
    neg = [p for p, y in pairs if not y]
    if not pos or not neg:
        return None
    wins = sum(1.0 if p > q else 0.5 if p == q else 0.0
               for p in pos for q in neg)
    return round(wins / (len(pos) * len(neg)), 4)


def _brier(pairs):
    if not pairs:
        return None
    return round(sum((p - (1.0 if y else 0.0)) ** 2 for p, y in pairs)
                 / len(pairs), 4)


def _mean(xs):
    return round(sum(xs) / len(xs), 4) if xs else None


def _probabilistic(valid_claims):
    forecasts = [c for c in valid_claims
                 if c.get("confidence") is not None and not c.get("abstained")]
    scored = [c for c in forecasts if c.get("outcome") is not None]
    pairs = [(float(c["confidence"]), bool(c["outcome"])) for c in scored]
    with_base = [c for c in scored if c.get("baseline_probability") is not None]
    base_brier = _brier([(float(c["baseline_probability"]),
                          bool(c["outcome"])) for c in with_base])
    paired_brier = _brier([(float(c["confidence"]), bool(c["outcome"]))
                           for c in with_base])
    skill = round(1.0 - paired_brier / base_brier, 4) \
        if paired_brier is not None and base_brier else None
    bands = []
    for lo, hi in BANDS:
        in_band = [(p, y) for p, y in pairs
                   if lo <= p < hi or (hi == 1.0 and p == 1.0)]
        bands.append({"band": f"{lo:.1f}-{hi:.1f}", "n": len(in_band),
                      "mean_confidence": _mean([p for p, _ in in_band]),
                      "observed_rate": _mean([float(y) for _, y in in_band])})
    fam = {}
    for label in ("familiar", "unfamiliar", "unknown"):
        sub = [(float(c["confidence"]), bool(c["outcome"])) for c in scored
               if _familiarity(c) == label]
        fam[label] = {"n_scored": len(sub), "brier": _brier(sub),
                      "mean_confidence": _mean([p for p, _ in sub]),
                      "observed_rate": _mean([float(y) for _, y in sub])}
    n_abstained = sum(1 for c in valid_claims if c.get("abstained"))
    return {
        "n_forecasts": len(forecasts), "n_scored": len(scored),
        "n_pending": len(forecasts) - len(scored),
        "brier": _brier(pairs),
        "baseline": {"n": len(with_base), "brier": base_brier,
                     "forecast_brier_on_same_subset": paired_brier},
        "brier_skill_vs_baseline": skill,
        "mean_confidence": _mean([p for p, _ in pairs]),
        "observed_rate": _mean([float(y) for _, y in pairs]),
        "directional_accuracy":
            _mean([float((p >= 0.5) == y) for p, y in pairs]),
        "confidence_bands": bands,
        "discrimination": {
            "auc_confidence_vs_outcome": _auc(pairs),
            "mean_confidence_outcome_true": _mean([p for p, y in pairs if y]),
            "mean_confidence_outcome_false": _mean([p for p, y in pairs if not y])},
        "abstention": {"n": n_abstained,
                       "rate": round(n_abstained / len(valid_claims), 4)
                               if valid_claims else 0.0},
        "familiarity": fam}


def score(data):
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    plans, claims = data.get("plans", []), data.get("claims", [])
    invalid, valid_plans, valid_claims, invalid_verdicts = [], [], [], 0
    for i, p in enumerate(plans):
        if isinstance(p, dict) and isinstance(p.get("done"), bool):
            valid_plans.append(p)
        else:
            invalid.append({"index": i, "kind": "plan",
                            "errors": ["plan needs a boolean 'done'"]})
    for i, c in enumerate(claims):
        errs = validate_claim(c)
        if errs:
            if isinstance(c, dict) and "verdict" in c \
                    and c["verdict"] not in VERDICTS:
                invalid_verdicts += 1
            invalid.append({"index": i, "kind": "claim", "errors": errs})
        else:
            valid_claims.append(c)
    closure = (sum(1 for p in valid_plans if p["done"]) / len(valid_plans)
               if valid_plans else None)
    verdict_claims = [c for c in valid_claims
                      if c.get("verdict") in VERDICTS and not c.get("abstained")]
    counts = {v: sum(1 for c in verdict_claims if c["verdict"] == v)
              for v in VERDICTS}
    share = counts["unscorable"] / len(verdict_claims) if verdict_claims else 0.0
    prob = _probabilistic(valid_claims)
    prob["unscorable_rate"] = round(share, 4)
    return {"plans": len(plans), "valid_plans": len(valid_plans),
            "plan_to_deed_closure": closure,
            "claims": len(claims), "valid_claims": len(valid_claims),
            **counts, "unscorable_share": round(share, 4),
            "unscorable_denominator": len(verdict_claims),
            "unscorable_tripwire": share > UNSCORABLE_LIMIT,
            "invalid_verdicts": invalid_verdicts,
            "invalid_records": len(invalid), "invalid_details": invalid,
            "legacy_verdict_metrics": {**counts,
                                       "unscorable_share": round(share, 4)},
            "probabilistic": prob,
            "strict_failure": bool(invalid) or share > UNSCORABLE_LIMIT}


def selftest():
    r = score({"plans": [{"done": True}, {"done": True}, {"done": False},
                         {"done": True}],
               "claims": [{"verdict": v} for v in
                          ["agree"] * 6 + ["disagree"] + ["unscorable"] * 3]})
    assert r["plan_to_deed_closure"] == 0.75 and r["unscorable_share"] == 0.3
    assert r["unscorable_tripwire"] is True and r["strict_failure"] is True
    r2 = score({"plans": [], "claims": [{"verdict": "agree"}] * 9
                + [{"verdict": "unscorable"}]})
    assert r2["unscorable_tripwire"] is False and r2["plan_to_deed_closure"] is None
    # Invalid verdicts are rejected before scoring: they cannot dilute the
    # unscorable share, and they fail strict mode on their own.
    r3 = score({"plans": [], "claims": [{"verdict": "unscorable"}]
                + [{"verdict": "maybe"}] * 9})
    assert r3["unscorable_share"] == 1.0 and r3["invalid_records"] == 9
    assert r3["invalid_verdicts"] == 9 and r3["strict_failure"] is True
    # Probabilistic scoring: Brier vs baseline, bands, discrimination.
    r4 = score({"plans": [], "claims": [
        {"claim": "synthetic a", "confidence": 0.9, "baseline_probability": 0.5,
         "forecast_time": "2026-01-01T09:00:00Z",
         "checkpoint": "2026-01-02T09:00:00Z",
         "outcome_definition": "synthetic", "outcome": True,
         "evidence": "synthetic", "familiarity": "familiar"},
        {"claim": "synthetic b", "confidence": 0.6, "baseline_probability": 0.5,
         "outcome": False, "familiarity": "unfamiliar"},
        {"claim": "synthetic c", "confidence": 0.7, "outcome": None},
        {"abstained": True}]})
    p = r4["probabilistic"]
    assert p["n_scored"] == 2 and p["n_pending"] == 1
    assert p["brier"] == round(((0.9 - 1) ** 2 + 0.6 ** 2) / 2, 4)
    assert p["baseline"]["brier"] == 0.25 and p["brier_skill_vs_baseline"] > 0
    assert p["discrimination"]["auc_confidence_vs_outcome"] == 1.0
    assert p["abstention"] == {"n": 1, "rate": 0.25}
    assert p["familiarity"]["familiar"]["n_scored"] == 1
    assert r4["invalid_records"] == 0
    r5 = score({"plans": [], "claims": [{"confidence": 1.4, "outcome": True}]})
    assert r5["invalid_records"] == 1 and r5["probabilistic"]["n_scored"] == 0
    print("calibration selftest PASS")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if not a.input:
        ap.error("--input required (or --selftest)")
    r = score(json.loads(Path(a.input).read_text()))
    print(json.dumps(r, indent=2))
    if r["invalid_records"]:
        print(f"INVALID: {r['invalid_records']} record(s) rejected before "
              f"scoring: {r['invalid_details']}")
    if r["unscorable_tripwire"]:
        print(f"TRIPWIRE: unscorable share {r['unscorable_share']:.0%} > 20% — "
              "phrase claims in scorable form at logging time.")
    sys.exit(1 if (a.strict and r["strict_failure"]) else 0)
