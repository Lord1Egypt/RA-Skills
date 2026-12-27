---
license: MIT-0
name: iron-bird-uncertainty
description: Carry inspection uncertainty into a standalone interval decision.
---

# Is the whole interval inside the drawing limits?

Use without plugins. Record specimen, drawing revision, method, conditions,
reading x, expanded uncertainty U with coverage basis, and inclusive limits.
Confirm they apply to the same configuration and convert to a common unit
before comparison. Missing or invalid U blocks a decision; never infer zero
from silence or substitute the calibration contribution for total U.

## Synthetic example

Drawing B allows 9950 through 10050 µm. S1 reads 10040 µm with supplied
expanded U of 30 µm. Subtract and add U: [10010, 10070] crosses the upper
limit even though the point is inside. Under this exercise rule, accept
only full containment; reject only strictly disjoint intervals. Otherwise
report inconclusive, including outside intervals touching one boundary.

## Portable decision

Copy this JSON. Request measurement review rather than narrowing U to fit.
Reopen on a specimen, method or drawing change. This does not estimate U,
validate coverage, release a batch or transfer S1 evidence to S2.

```json
{
  "schemaVersion": 1,
  "id": "uncertainty-example",
  "projectId": "synthetic-inspection",
  "revision": 1,
  "synthetic": true,
  "source": "Synthetic inspection sheet A1",
  "specimen": "S1",
  "drawing": "B",
  "method": "Comparator M1 at 20 °C",
  "unit": "µm",
  "limits": [
    9950,
    10050
  ],
  "reading": 10040,
  "expanded": 30,
  "basis": "Supplied total expanded uncertainty, k=2",
  "interval": [
    10010,
    10070
  ],
  "result": "inconclusive",
  "dissent": "Point-only comparison would accept",
  "next": "Request a justified more precise method for S1."
}
```

## Check the example offline (Node 24)

From the installed skill directory, run:

```sh
node run.mjs 10040 30
```

The two arguments are reading and total expanded uncertainty in whole
micrometres for this synthetic S1 example only. Expect an inconclusive
interval of 10010 through 10070. Missing or invalid uncertainty stops
the exercise. This local command does not test agent discovery or execution.
