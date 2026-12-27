---
license: MIT-0
name: iron-bird-verification
description: Verify a scoped claim against a contract and separate the result from validation of intended use.
---

Use this file alone in conversation, without plugins. Ask “What would count as a failure before seeing the result?”

1. Pin project, revision, claim, criterion, assumptions, dependencies and limits. For hardware include specimen, design, as-built state, units and conditions. Agree the rule before inspecting results to avoid moving the goalposts.
2. Verification asks whether the specification is met. Choose an independent oracle: use offset-aware subtraction for elapsed time because both instants need a common clock. Compare supplied observations only; do not invent runs. With no authorized runner for a required test report blocked. Ask for fresh physical observations, never automate them.
3. Return a new JSON record per check. Explain discrepancies and what would change the result. Missing criteria mean unknown; ambiguous evidence is inconclusive. Preserve old results as stale on relevant changes and request authorized rechecks. No approval or certification.
4. Validation asks whether this meets the intended need. Ask for distinct evidence from representative use; passing a numerical check cannot show a traveler understands the display.

Try this synthetic desk check: assume supplied offsets are correct. UTC 06:30 to 10:15 is 225 minutes, not the 405 obtained by subtracting wall clocks. A UTC control with the same instants should also yield 225.

```json
{
  "schemaVersion":1,"projectId":"demo","id":"duration-A","revision":1,
  "source":"synthetic output A","author":"analyst","recordedAt":"2026-12-16T12:10:00Z",
  "contract":"elapsed minutes between instants, A only",
  "inputs":["2027-03-14T23:30-07:00","2027-03-15T06:15-04:00"],
  "expected":225,"observed":405,"status":"failed",
  "reason":"Offset-blind subtraction adds 180 minutes",
  "next":"Compare corrected output for A and the UTC control on a new revision",
  "validation":"unknown: need traveler comprehension evidence"
}
```
