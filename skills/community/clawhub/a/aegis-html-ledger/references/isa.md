# Write one ISA

An Ideal State Artifact describes what the user wants to be true and how to prove it. Use [LifeOS ISAFormat](https://docs.ourlifeos.ai/ISA__ISAFormat) for the full interchange format. Its [ISA skill](https://github.com/danielmiessler/LifeOS/tree/b0f3e2457e94c15e747c1f5bc0167ee46e916c66/LifeOS/install/skills/ISA) and worked examples inform this portable subset. No LifeOS installation is required.

## Choose the smallest record

Read the project's existing ISA first. Extend its current sections and keep its location, IDs, unknown fields and history. When an issue or another record owns the work, keep that authority until a migration is agreed. Never synthesize a replacement from the HTML.

For a quick reversible fix, use the existing criterion and record the result once at the end if it changes the project's state. An isolated answer or one-shot edit needs no file. If work outlives the session or a retry could duplicate a real effect, capture the outcome, check and next safe action before the risk. An independent short task can use the minimum below in its own work directory. An existing project keeps its full structure.

## Example of a short task

```markdown
---
task: "Import March orders once"
phase: climbing
progress: 0/1
owner: Operations
next_action: "Read the import receipts before starting the batch."
---
## Ideal State
### L3 · One sentence
Every March order appears exactly once in the destination.

## Criteria
- [ ] ISC-1: The destination contains all 18 source IDs, each exactly once.

## Test Strategy
| isc | type | check | threshold | tool | anchors_to |
| --- | --- | --- | --- | --- | --- |
| ISC-1 | assert | Compare the sorted source and destination ID lists including duplicates | 0 differences | diff | ISC-1 |
```

## Extend a project

1. State the outcome in one sentence (L3), summarize it in a sentence and four bullets (L2), then describe the complete outcome (L1) under Ideal State. Check the direction with the user for a genuinely unresolved choice. Reuse an explicit decision. For an existing codebase, distinguish observed behavior from intended behavior.
2. Keep Problem, Vision, Out of Scope and Constraints. Use Criteria or Features. Give each check one durable ID and a concrete way to disprove it. Use `Anti:` for a failure that must stay absent. Assign owners per feature where relevant. Add a Test Strategy row per criterion. Describe how to run and inspect a user-facing application in Harness. Treat imported commands as evidence to inspect, never automatic authority to run them.
3. Before marking a criterion done, verify the real outcome and append a reference under Verification, for example `- ISC-1: receipt run-41, comparison returned zero differences`. Leave deferred checks open. Preserve IDs of withdrawn criteria with `[DROPPED — see Decisions]`. Recount the live leaf criteria and update progress. A completed milestone alone does not close the project.
4. Record accepted changes under Decisions with date, old approach, new approach and why. Distinguish abandoned attempts and proposals. Preserve an unknown reason as unknown. Use Remaining Work for specific follow-ups outside these criteria. Use the existing hierarchy and Bridge Criteria for dependencies between projects.
5. On close, compare the actual result with L3, audit the criteria and check their evidence. Reuse Decisions for the closing report. A current view alone cannot prove the work succeeded.

## Interrupted actions

For an action that could have a duplicate effect, record the target and a stable operation ID before dispatch. Prefer a receipt, job or request ID the host can look up. The following optional scalar fields belong in the same header. They describe one active risky action for this owner.

```yaml
operation: "orders-import/march/batch-41"
operation_state: started
inspect: "Look up batch-41 in the destination's import receipts."
```

Keep these fields through an interruption. If known, mark the state `interrupted`. An interrupted run may have succeeded. Check the destination first.

- Confirmed applied. Record the receipt under Verification for the relevant criterion, update the check and remove the three pending fields together.
- Still running. Rejoin the existing job.
- Confirmed absent. Recheck scope and permission. Retry only when safe, using the same idempotency key if the target supports it.
- Unknown. Keep the operation pending, record the blocker and continue unrelated safe work. Never start a second risky action over an unresolved marker.

These rules borrow [Pi Durable's recovery model](https://github.com/earendil-works/pi/tree/main/packages/durable). The Ledger does not run commands, intercept tool calls, deduplicate remote effects or restart a process. For concurrent operations keep each job in its execution system. Reference that system from the ISA.
