---
license: MIT-0
name: iron-bird-assurance
description: Build a scoped assurance argument and reopen it when contrary evidence defeats the reasoning.
---

# What would change your mind?

Use on paper or in conversation without plugins. Ask for one decision,
the exact version under review and the evidence someone else could check.
Start open. Never invent missing observations.

## Copy this case card

- ID, revision, author and date:
- Claim: what must be true, for which build, conditions and limits?
- Evidence: source, observation, units, method, time and uncertainty:
- Warrant: why would those observations support this claim? Which
  assumptions connect them? What is still untested?
- Defeater: what counterexample or broken assumption would change the decision?
- Rebuttal: what is the strongest reason to discount that objection?
  Cite the check that resolves it, or mark it unresolved.
- Disposition, remaining doubt, next check and owner:

Append a dated revision linked to the previous one for each challenge.
Keep the original argument, evidence and dissent. If new evidence contradicts
the claim or undermines its warrant, reopen it and pause decisions relying
on it. If scope is unclear, hold reliance pending clarification. Route
unrelated evidence to its own case. Do not silently restore support after
a correction: require a new review against the applicable version.

## Synthetic exercise: one slow replay

On 2026-12-17 reviewer R records case T revision 1. Claim: every replay of
fixture F on simulator build B finishes in at most 100 ticks. The simulator
counts integer ticks from input to completion. Log L1 reports 94 and 98.
Warrant: repeated runs support the prediction if the starting state is
identical and execution deterministic. That assumption is unverified;
the first two runs give provisional support, not proof.

Which observation changes T? Log L2 records 110 ticks on build C. Log L3
records 101 ticks on B. Both use F and the same timing convention.

**Revision 2, R, 2026-12-17, follows T:1 — reopened.** L2 belongs to C.
L3 defeats the universal claim for B. Rebuttal: perhaps the timer included
setup. The recorded start and end events use the original boundaries, so
that explanation fails. Preserve L1. Ask the simulator owner to compare
initial states and replay L3 independently. A fast retry alone cannot
erase the slow run. No release or safety approval follows.

Optional self-check with Node 24: run node case.test.mjs from this folder.
The numbers below replay this example only.

```json
{"build":"B","fixture":"F","limit":100,"initial":[94,98],"challenges":[{"log":"L2","build":"C","fixture":"F","ticks":110},{"log":"L3","build":"B","fixture":"F","ticks":101}]}
```
