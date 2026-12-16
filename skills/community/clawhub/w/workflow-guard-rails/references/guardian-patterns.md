# Guardian Patterns — Evidence and Decisions

Use these patterns to interpret material supplied in the task. Keep a clear distinction between an observed outcome, a proposed action, and permission to act.

| Guard | Useful evidence | Decision when evidence is insufficient |
|---|---|---|
| 1. Pre-execution | Required inputs, owner-approved scope, acceptance criteria, stable action key | Hold. Name the missing prerequisite. |
| 2. Checkpoint | Last verified state, evidence ID, intended next step | Hold recovery at the last verified safe state. |
| 3. Side-effect queue | Proposed destination or scope, independent validation result, separate permission | Report the action as pending; do not dispatch it. |
| 4. Retry budget | Attempt count, explicit budget, evidence of the preceding outcome | Keep replay on hold if the budget or previous outcome is unknown. |
| 5. Result validation | Results from an independent check tied to the same artifact or action | Hold if assertions fail or evidence belongs to another artifact. |
| 6. Audit and drift | Verified outcomes, approved decisions, last successful comparable baseline | Report gaps; do not manufacture a trend from missing or failed runs. |
| 7. Failure-rule draft | Confirmed failure, supported cause, recurrence evidence | Return a draft only. If the cause is unknown, say so. |

## Example: uncertain delivery

A checkpoint says a delivery was attempted, but the response was lost. The checkpoint proves an attempt, not delivery. Review evidence already supplied by the owner. Without an authoritative outcome, report **hold** and keep any replay pending. If delivery is confirmed, mark the original effect as complete. If non-delivery is confirmed, reassess retry budget and authorization before reporting eligibility.

## Example: empty success

An aggregate report expects five completed items; an independent count shows zero. Equality between two empty lists cannot satisfy an expectation of substantive output. Mark validation failed and show which assertion was not met. If the same confirmed failure recurs, note eligibility for separate rule review rather than changing standing policy.

## Example: baseline after a missed run

The last slot failed before verification. The owner supplied one earlier successful run using the same metric definition. Use that successful run as the baseline and keep the failed slot visible as a separate operational gap. If no comparable successful baseline was supplied, report that drift cannot be assessed.

## Draft failure rule fields

Symptom; confirmed evidence; cause or unknown; proposed prevention; observed recurrence count; eligibility for separate review. For eligibility, require recurrence of the same failure or explicit human confirmation. Preserve the distinction between a draft and an approved standing rule.
