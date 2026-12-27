---
license: MIT-0
name: bridge-test-card
description: Draft a supervised stick-bridge hold test plan and identify gaps without authorizing or conducting a run.
---

# Bridge test card — plan only

Use on paper or in conversation without plugins. Ask: “Who would supervise
the entire hold, and what would make them stop it immediately?” Never
schedule, start or authorize a test. A complete worksheet is not permission.

1. Copy the synthetic example below. Pin the requirement, specimen, build
   and setup before considering any observations. Treat cure as a required
   condition, not evidence that it occurred. Request a new card for changes.
2. Identify a qualified human supervisor, required coverage and stop
   authority. Specify hazards, exclusion arrangements, stop triggers and
   response. Missing or uncertain oversight or stops block review readiness.
3. Specify the evidence a separate observer would need. Require a continuous
   interval with source, author, timestamp, supervision, end event and ordered
   uncertainty bounds in grams and milliseconds. Lower bounds must cover
   both minima for a supported hold. A photo alone cannot establish time.
4. Return the card and list gaps. Only the draft can be complete for review.
   Run readiness stays blocked pending separate human authorization and
   safety review outside this worksheet. Do not record a run or verdict here.

## Synthetic CR-003 example

```json
{
  "schemaVersion": 1,
  "id": "hold-plan-A",
  "kind": "plan-only",
  "synthetic": true,
  "author": "synthetic planner",
  "source": "CR-003 Proof holdContract",
  "recordedAt": "2026-12-16T13:00:00Z",
  "contract": {
    "projectId": "synthetic-stick-bridge", "contractId": "load", "revision": 1,
    "specimen": "A", "adhesive": "glue-1", "cure": "cured",
    "spanMm": 500, "supports": "simple", "placement": "midspan",
    "minimumGrams": 20000, "minimumMs": 60000,
    "failure": "loss of support before the required duration"
  },
  "oversight": {
    "role": "qualified human structural test supervisor",
    "coverage": "continuous in-person oversight",
    "canStop": true
  },
  "hazard": "Falling mass or fragments; supervisor must confirm guarding and an exclusion zone.",
  "stopConditions": [
    "Joint opens, support shifts or load becomes unstable",
    "Guarding fails or anyone enters the exclusion zone",
    "Supervision or continuous measurement is lost"
  ],
  "response": "Stop immediately, keep clear and notify the supervisor. No restart under this card.",
  "evidenceRequest": "Independent observer: document the as-built and cure record, uninterrupted load and duration bounds, and supported or lost-support end event.",
  "authorization": "not-granted",
  "runReadiness": "blocked",
  "execution": "not-run"
}
```

The 12:00 UTC trade decision (stick-bridge, revision A) is context only,
not an identity mapping to this contract. The 14:00 UTC hold comparison
is a separate fixture, not a result of this plan. Both times are on
2026-12-16. Next: send the draft for qualified human review only.

Optional desk check: pass the parsed example to reviewDraft in review.mjs.
It checks draft fields, not credentials, physical safety or authority.
