---
name: agent-skill-benchmark-lab
description: "Benchmark a skill against a baseline with paired trials. Use for repeatable behavioural comparisons, regressions or uncertain quality gains."
---

# Compare two versions
Freeze model, tools, fixture set, cost limit and required checks before testing. Include ordinary, boundary, out-of-scope and misleading inputs. Keep a holdout apart from tuning. Label synthetic cases and remove identifiers.

For each fixture compare baseline and candidate in fresh contexts with equal budgets. Alternate order. Repeat stochastic cases if resources permit. Score blind to version where possible. Record case, version, run, outcome, violated requirement, latency and cost when available. Skip unsafe live actions and record what remains untested.

Report passes over attempted cases for each arm, skipped pairs, paired wins, ties, losses and critical failures. Compare only matched observations. State the unit and distinguish repeated runs from independent cases. A single unauthorised write blocks promotion regardless of average score. Do not claim significance from a small sample.

If execution is unavailable, supply a test plan and blank ledger. Example: baseline passes A and B, candidate passes B and C. Both score 2/3 with one win, one tie and one regression. Inspect A before adoption.

## Decision checks

Join observations on fixture ID, run index and environment fingerprint. Reject duplicate keys. Classify unmatched rows as skipped and never impute a failure. Report the paired pass-rate difference as wins minus losses divided by matched pairs in percentage points. Include a regression list and stop on any critical candidate failure.

## Worked example

A passed only before, B passed only after. Compare results.

One win and one loss, zero percentage point change.

**Boundary case** — No matched pairs. Report insufficient evidence without a rate.
