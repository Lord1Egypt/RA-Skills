# Commissioning — seeing-somebody skill and instrument bundle

Built 2026-12-11. Ships as one skill with companion instruments.

## (1) Falsifiable claim

An agent with no prior context can read `SKILL.md`, run
`python3 run_selftests.py` cold, get all instruments passing on
synthetic data, then point the fold, tripwires, and calibration
scorer at its own systems and receive honest reports — impaired
where impaired, unscorable counted — by configuration only.

## (2) Tripwires that would prove it broken

- Any self-test fails cold, or needs a non-stdlib dependency.
- The replay leakage test ever passes a future event.
- The consultation logger accepts a steady/middle claim, or an
  entry without "what it changed".
- The fold reports whole while a configured system is missing or
  stale, or diagnose-vs-ledger disagreement goes unreported.
- Any template or fixture contains a real person's data, or a form
  invites predicting a person. Prediction about a person is a
  protocol breach.
- Unscorable share above 20% passes strict calibration silently.

## (3) Stranger test

Cold copy to a temp directory; run the self-tests and the replay
demo from outside the package; read README only. A small model
with only this package can state the asymmetry — predict yourself,
never your person — and run one instrument correctly.

## (4) Review date

2027-01-11. Re-run self-tests, check tripwires, render verdicts,
set the next date.

## Amendment 2026-12-13 — instrument fixes and calibration probabilities

In response to an independent review of the kit (instrument gaps and
the absence of probabilities in calibration scoring). Local changes;
experiments the review proposed (blinded sham-state trials, external
observer comparisons) are noted recommendations, not run here.

### (1) Falsifiable claim

Each repaired instrument now refuses the specific false comfort it
previously allowed: invalid calibration records are rejected before
scoring and cannot dilute the unscorable share; a configured-but-
missing previous fold impairs unless first boot is declared; fold
freshness follows the source's own observation timestamp (mtime only
as an explicitly marked fallback); ledger comparison covers the union
of system names; consultation fields validate independently; replay
forecasts use only pre-issuance data with a vocabulary frozen at
training time and report a persistence baseline; ablation requires
matched trials, effect direction, and an uncertainty interval before
calling a component load-bearing; and the no-person-prediction rule
is enforced by a structured ledger subject schema. Probabilistic
claims score by Brier score against a stated baseline, confidence
bands, discrimination, abstention/unscorable rates, and a
familiar/unfamiliar split, separately from legacy verdict metrics.

### (2) Tripwires that would prove it broken

- Any test in `tests/test_instruments.py` fails cold, or needs a
  non-stdlib dependency.
- The replay end-to-end leakage invariant fails: appending, removing,
  or changing post-issuance data changes a forecast.
- An invalid verdict dilutes the unscorable share, or strict
  calibration passes with invalid records present.
- The fold reports whole with a configured previous fold missing
  (undeclared), or calls a source alive on a fresh mtime over a stale
  observation timestamp.
- A ledger entry with a person subject, or no structured subject,
  passes the `ledger_subjects` tripwire.
- An ablation verdict of load-bearing from a mean difference whose
  uncertainty interval crosses the threshold.

### (3) Stranger test

Cold copy to a temp directory; run `python3 run_selftests.py` and
`python3 tests/test_instruments.py` from outside the package, then
score the synthetic fixtures. All data synthetic; no real person's
data anywhere in the package.

### (4) Review date

2027-01-11 (unchanged). Re-run self-tests and the instrument tests,
check tripwires, render verdicts, set the next date.
