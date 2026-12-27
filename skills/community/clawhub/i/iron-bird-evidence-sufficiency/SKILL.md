---
license: MIT-0
name: iron-bird-evidence-sufficiency
description: Identify the observation missing from a bridge claim using a standalone worksheet.
---

# Identify the observation missing from a bridge claim

A low-load observation cannot distinguish two capacity hypotheses. Work on paper or in conversation without plugins.
Copy the JSON below, replacing the synthetic inputs and source references.
Keep unknowns explicit. Return the revised record and next decision;
this worksheet grants no execution or approval authority.

## Ask what would look different

1. State the exact specimen, revision, load and hold time claimed.
   Reject substitutions, missing provenance and uncalibrated observations
   as support. Preserve them separately rather than silently dropping them.
2. Write down a rival that denies the claim. Predict both outcomes under
   the observed conditions. If both predict the observation, mark it
   inconclusive, not failed. Repetition at the same load will not help.
3. Find a permitted observation where predictions diverge. Request an
   existing scoped trace first. Require setup, calibration, duration and
   any early stop reason. An interrupted trace may still be inconclusive.
4. A complete matching hold supports only that specimen and setup; documented
   joint separation before the deadline contradicts the claim. Neither
   establishes general design safety.

## Synthetic example

```json
{
  "schemaVersion": 1,
  "id": "sufficiency-01",
  "projectId": "synthetic-stick-bridge",
  "revision": 1,
  "synthetic": true,
  "source": "fixture log L1, calibrated rig R1",
  "build": "B@2",
  "claim": "B sustains 20 kg for 60 s",
  "observed": {
    "kg": 10,
    "seconds": 60,
    "held": true
  },
  "hypotheses": [
    {
      "capacityKgAt60s": 20
    },
    {
      "capacityKgAt60s": 15
    }
  ],
  "status": "inconclusive",
  "requested": {
    "kg": 20,
    "seconds": 60,
    "status": "Not run"
  },
  "next": "Ask supervisor for B@2 calibrated R1 trace at target, including any early separation."
}
```
