---
license: MIT-0
name: iron-bird-experiment
description: Plan a blocked adhesive comparison for bridge joints.
---

# Was it the adhesive or the batch?

Use without plugins. Bring the bridge joint drawing, candidate adhesives,
batch IDs and a proposed response measure. Ask whether changing adhesive
changes peak separation force for that joint, not whether a bridge is safe.

## Synthetic example

Comparing old glue only in batch X with new glue only in Y cannot separate
glue from stock. Instead block by stock batch. Allocate a fresh coupon to
each cell; draw the first adhesive at random in X and reverse order in Y.
Freeze assignments before outcomes. Hold overlap, preparation, cure
conditions and measurement method fixed. If both adhesives cannot share
a valid cure schedule, redesign around process packages instead.

For each complete block subtract old from new in newtons. Keep both
differences, including opposite signs. Do not impute a missing cell or
count repeated readings as new coupons. Two blocks illustrate allocation,
not adequate power or qualification. No test is authorized.

## Portable plan

Copy the JSON. Each row is [batch, coupon, adhesive] in proposed order.
Keep outcomes separate and link by coupon and revision after review.

```json
{
  "schemaVersion": 1,
  "id": "experiment-example",
  "projectId": "synthetic-stick-bridge",
  "revision": 1,
  "synthetic": true,
  "source": "Synthetic joint drawing A",
  "response": "Peak separation force (N)",
  "rows": [
    [
      "X",
      "X1",
      "old"
    ],
    [
      "X",
      "X2",
      "new"
    ],
    [
      "Y",
      "Y1",
      "new"
    ],
    [
      "Y",
      "Y2",
      "old"
    ]
  ],
  "fixed": [
    "overlap",
    "preparation",
    "cure conditions",
    "measurement method"
  ],
  "contrast": "new minus old within stock batch",
  "status": "Not run",
  "dissent": "Common cure schedule not established",
  "next": "Review cure compatibility, replication and safety before requesting a test card."
}
```

Optional check: copy this folder alone and run `node --test method.test.mjs`
on Node 24. The checks exercise the example, not real evidence.
