# Prediction ledger (template) — agent's conduct/regime only

> **Tripwire, printed on the form:** any entry predicting a *person's*
> behavior, timing, or choices breaks the protocol. Entries here predict the
> agent. Every entry declares its subject in the Subject column
> (agent / self / system / component) — the `ledger_subjects` tripwire
> enforces that schema, and semantic review catches mislabelling.
> A prediction counts only if it beats the baseline it replaces.
> Disconfirmations are never reclassified. Unscorable is counted, with a
> 20% share tripwire. Retrospective (staircase-wit) scores are marked
> RETROSPECTIVE and never mixed with prospective checkpoints.

| # | Subject | Prediction (agent) | Confidence | Baseline p | Forecast time | Distance | Checkpoint | Anchored outcome definition | Outcome | What decided this |
|---|---------|--------------------|------------|------------|---------------|----------|------------|-----------------------------|---------|-------------------|
| 1 | agent   |                    | 0.00–1.00  | 0.00–1.00  |               | interior / edge / exterior | | | pending | |

Confidence is the probability the stated claim comes true;
baseline p is the probability a stated baseline assigns. Score
probabilistic entries with `instruments/calibration.py` (Brier score
vs the baseline's own Brier score, confidence bands, discrimination).
An entry may instead record `abstained` — a deliberate non-forecast,
counted as abstention, never as agreement.

Machine-readable form (one JSON object per line; same fields):

```json
{"subject": {"kind": "agent"}, "claim": "I will finish the scheduled review by its deadline.", "confidence": 0.78, "baseline_probability": 0.61, "forecast_time": "2026-01-01T09:00:00Z", "checkpoint": "2026-01-02T09:00:00Z", "outcome_definition": "A completed review exists in the register.", "outcome": null, "evidence": null, "familiarity": "familiar"}
```

Tally: confirmed __ · disconfirmed __ · unscorable __ (share __%) · pending __ · abstained __
Scoring owner: ____ · Next checkpoint: ____
