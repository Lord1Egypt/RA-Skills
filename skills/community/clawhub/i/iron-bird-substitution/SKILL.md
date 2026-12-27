---
license: MIT-0
name: iron-bird-substitution
description: Separate replacement evidence from historical bridge results using a standalone worksheet.
---

# Separate replacement evidence from historical bridge results

A supplier swap can inherit an obsolete load pass. Work on paper or in conversation without plugins.
Copy the JSON below, replacing the synthetic inputs and source references.
Keep unknowns explicit. Return the revised record and next decision;
this worksheet grants no execution or approval authority.

## Review a supplier change

1. Pin both builds, part revisions, decision date and the original observation.
   Trace each claim to its inputs. A matched label or supplier statement
   is not an equivalence demonstration.
2. Mark dependent results stale for the new build. Preserve independent
   records only after checking identity, scope and expiry at time of use.
3. Separate calculations from inspection of the actual build and a new
   supervised performance observation. Record owner and missing evidence.
   If identity or cure is unknown, stop before requesting a load run.
4. Reassess only against new scoped records. Even a clean joint inspection
   cannot demonstrate a hold duration. Keep the decision open meanwhile.

This example follows CR-003 (#187) at the synthetic review date.

## Synthetic example

```json
{
  "schemaVersion": 1,
  "id": "substitution-01",
  "projectId": "synthetic-stick-bridge",
  "revision": 1,
  "synthetic": true,
  "source": "CR-003 synthetic log",
  "asOf": "2026-05-02",
  "history": {
    "build": "A",
    "part": "glue-1",
    "load": "passed 20 kg for 60 s",
    "massG": 480,
    "costUSD": 14
  },
  "replacement": {
    "build": "B",
    "part": "glue-2",
    "status": "Not run"
  },
  "stale": [
    "mass",
    "cost",
    "mitigation",
    "load"
  ],
  "fixture": {
    "revision": 1,
    "unchanged": true,
    "validUntil": "2026-06-01"
  },
  "analysis": "Buyer: recompute price times quantity plus other materials; require total below USD 15",
  "inspection": "Inspector: verify lot, cure and joint separation control; reweigh cured B below 500 g",
  "retest": "Supervisor: request B hold record at 20 kg for 60 s after inspection and calibration review",
  "next": "Designer: obtain lot and cure records; no verdict on B."
}
```
