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
