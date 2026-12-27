---
license: MIT-0
name: iron-bird-interface
description: Negotiate a timed inspection interface using a standalone worksheet.
---

# Negotiate a timed inspection interface

Producer and consumer disagree on timing. Work on paper or in conversation without plugins.
Copy the JSON below, replacing the synthetic inputs and source references.
Keep unknowns explicit. Return the revised record and next decision;
this worksheet grants no execution or approval authority.

## Contract negotiation

1. Ask each endpoint for its guarantee or need. Replace “send quickly”
   with a shared trigger, clock, deadline, payload unit and inclusive
   error bound. Keep original requirements beside any counterproposal.
2. Compare worst case, not typical latency. If the sender cannot guarantee
   the required deadline, keep the contract disputed even after a fast sample.
3. Replay the same reference and sequence ID through both endpoints. The
   sender records encoding and send time; the receiver checks ID, unit,
   decoded error and arrival against the same trigger. Reject stale IDs,
   wrong units, late arrivals and out-of-bound values; never reuse a prior value.
4. Both owners must agree to the same revision and retain both traces before
   acceptance. A fixture checks the protocol, not clock synchronization.

## Synthetic example

```json
{
  "schemaVersion": 1,
  "id": "interface-01",
  "projectId": "synthetic-stick-bridge",
  "revision": 1,
  "synthetic": true,
  "source": "gauge G and recorder R briefs",
  "producer": "G",
  "consumer": "R",
  "trigger": "sample ready, shared monotonic clock",
  "unit": "um",
  "maxError": 2,
  "guaranteedArrivalMs": 100,
  "requiredArrivalMs": 50,
  "conflict": "100 ms guarantee exceeds 50 ms requirement",
  "status": "disputed",
  "probe": {
    "id": 7,
    "reference": 1000,
    "encoded": 1002,
    "unit": "um",
    "sentMs": 10,
    "receivedMs": 50,
    "decoded": 1002,
    "receivedId": 7
  },
  "next": "G owner: propose a faster path or ask R owner to justify a revised deadline; repeat jointly."
}
```
