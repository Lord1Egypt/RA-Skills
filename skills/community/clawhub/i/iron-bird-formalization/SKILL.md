---
license: MIT-0
name: iron-bird-formalization
description: Route claims to appropriate assurance methods using a standalone worksheet.
---

# Route claims to appropriate assurance methods

A model result cannot establish physical strength. Work on paper or in conversation without plugins.
Copy the JSON below, replacing the synthetic inputs and source references.
Keep unknowns explicit. Return the revised record and next decision;
this worksheet grants no execution or approval authority.

## Route by what could settle the question

1. Split mixed claims. Specify scope, quantifier, assumptions and owner.
   Route universal deductions to proof; finite transition searches to
   model checking with explicit bounds. A clean bounded run is not a proof
   outside the explored model.
2. Route claims about the article to calibrated measurement and questions of
   acceptability to the responsible human. Preserve dissent and uncertainty.
3. For a formal candidate pin the model and property revision. Name initial
   state and allowed transitions. Try a violating trace before proving
   initialization and preservation. Reopen on revision or assumption change.
4. Return the routes and next obligation. No implementation correspondence,
   proof completion or physical qualification follows from this exercise.

## Synthetic example

```json
{
  "schemaVersion": 1,
  "id": "formalization-01",
  "projectId": "synthetic-stick-bridge",
  "revision": 1,
  "synthetic": true,
  "source": "synthetic substitution model M@1",
  "routes": {
    "proof": "All accepted load records match the current build revision",
    "modelCheck": "Search all sequences up to four accept/change steps over A and B for stale acceptance",
    "measurement": "Does specimen B hold 20 kg for 60 s?",
    "humanJudgment": "Is residual risk acceptable for a supervised trial?"
  },
  "invariant": {
    "id": "I1@1",
    "model": "M@1",
    "predicate": "accepted implies evidenceRev = buildRev",
    "assumptions": [
      "unique immutable revision IDs",
      "atomic transitions",
      "one specimen per model"
    ],
    "initial": "A, unaccepted, no evidence",
    "transitions": [
      "accept only matching evidence",
      "change clears acceptance"
    ],
    "status": "Not proved"
  },
  "next": "Model owner: try accept A then change to B without clearing acceptance; check preservation for both specified transitions."
}
```
