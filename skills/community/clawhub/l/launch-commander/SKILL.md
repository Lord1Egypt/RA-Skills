---
name: launch-commander
description: "Plan a cross-functional launch with dependencies, capacity and rollback gates. Use for launch calendars, readiness reviews and go or no-go calls."
---

# Launch Commander

## Define the gate

Collect the launch objective, market, earliest window, hard deadline, timezone, decision owner and explicit no-go conditions. List prerequisites with responsible roles, durations, dependencies, shared capacity, evidence and fallback. Never assume approval from silence.

## Schedule backwards

Topologically order dependencies and flag cycles. Calculate earliest starts from predecessor finishes, then latest starts from the deadline. Identify zero or negative slack and recheck competing work for the same person. Allow for time zones, non-working days and handoff buffers. If the plan is infeasible, show the earliest feasible window and the smallest scope reduction that retains all mandatory checks.

## Hand over

Produce a runbook with time, owner, precondition, verification, rollback trigger and escalation role. Include a limited pilot, monitoring interval and one post-launch reconciliation. Hold launch if a mandatory gate lacks evidence. Do not contact teams, schedule events, publish or change production systems.

## Worked example

Two independent three-hour tasks share one operator with four hours left. Can both ship?

No, six operator-hours are needed and the shortfall is two hours.

**Boundary case** — A second trained operator is approved. Parallel work fits if no other gates or handoffs exceed the remaining hour.
