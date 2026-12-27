---
license: MIT-0
name: iron-bird-fault-tree
description: Trace bridge load-path loss through a standalone fault tree.
---

# Does one broken path lose the span?

Use without plugins. Bring a revisioned load-path sketch, the load case,
and evidence for each path. Define one top event and one time window.
Work backwards: use OR for individually sufficient failures and AND
when all listed failures must coexist. Name shared dependencies once.

## Synthetic example

For the proposed hold on bridge A, assume either parallel path can carry
the demand alone, but both need the same bearing. Loss of continuity is
bearing loss OR (left loss AND right loss). List the smallest sufficient
sets: remove each member in turn to check minimality. The outer list is
OR; each inner list is AND. A true set establishes the modeled event;
a false member rules out its set. Otherwise keep the set unknown.
Only rule out the event if every set is ruled out.

A left separation with an intact bearing leaves the answer open until
the right path is checked. Do not infer independence, probabilities or
physical safety. If one path cannot carry the demand, redraw the tree.

## Portable worksheet

Copy this JSON, keeping evidence references and dissent with the revision.

```json
{
  "schemaVersion": 1,
  "id": "fault-tree-example",
  "projectId": "synthetic-stick-bridge",
  "revision": 1,
  "synthetic": true,
  "top": "Loss of continuity during hold",
  "assumption": "Either path alone carries demand",
  "cuts": [
    [
      "bearing"
    ],
    [
      "left",
      "right"
    ]
  ],
  "failed": {
    "bearing": false,
    "left": true,
    "right": null
  },
  "source": "Synthetic sketch A and hypothetical left separation",
  "result": null,
  "dissent": "Single-path capacity unverified",
  "next": "Request right-path evidence and review capacity assumption before relying on redundancy."
}
```

Optional check: copy this folder alone and run `node --test method.test.mjs`
on Node 24. The checks exercise the example, not real evidence.
