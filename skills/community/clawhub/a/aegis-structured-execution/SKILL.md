---
name: aegis-structured-execution
description: "Use when a multi-stage OpenClaw project spans agents, hosts or sessions. Track scope, decisions, checks and recovery points so another agent can resume safely."
user-invocable: true
disable-model-invocation: true
---

# Aegis Structured Execution

At a break in the work, record what changed, the strongest check that ran
and the next action with its owner. Reuse the project's checkpoint. Keep a
failed check visible until a later result addresses that same failure.
On resume, verify any step with an unknown outcome before repeating it.

Try `/skill aegis-structured-execution Verify this upgrade in a test workspace. Preserve the live setup and record what still needs testing.`

Use it for multi-stage work where a change of agent, machine or session could
lose a decision. A small edit can use its existing acceptance check directly.

## Establish the result

1. Identify the deliverable, scope, exclusions, source of truth and observable
   acceptance check. Name the active agent, project and execution host when
   known. Separate what already works from the intended change.
2. Locate the project's existing checkpoint and record the work before it
   starts. Use `aegis-html-ledger` for the local record when available.
   If the companion is missing, use an authorized project record. Without
   file access, give a portable checkpoint in a private conversation and
   flag the missing durable copy.
3. Before a consequential step, record the current state, intended action and
   recovery point. Split work when the evidence, authority or execution host
   changes. Preserve unrelated work and keep one owner per write.

## Execute and verify

- Use the tools authorized for this session. A Gateway may run on another
  host. Confirm that the actual execution environment can reach the project
  and dependencies before relying on them.
- When delegation is appropriate and authorized, give each helper a bounded
  scope and a check. Inspect its returned evidence before accepting the
  result. Keep the final decision with the coordinator.
- On a plan change, failure or handoff, record the observed result, evidence,
  uncertainty, protected state and exact next action. Recheck an interrupted
  operation before repeating it.
- Keep records local by default. A cloud copy requires authorization for the
  project, account, destination and content. Exclude credentials, private
  conversations, personal records and restricted project material. If no
  cloud copy is authorized, record that sync is off and continue locally.

## Issues and delivery

Confirm the problem before suggesting an issue. When publication is in scope,
follow the project's tracker policy. Link a simple fix to its issue. For a
complex change, link the first PR to an umbrella issue. Split dependent fixes
into ordered PRs and use parallel PRs only for independent work. Otherwise
keep the proposed split local.

Give the strongest level supported by evidence, using `implemented`,
`code_proven`, `test_proven`, `runtime_proven` or `end_to_end_proven`.
Distinguish discovery, execution and confirmation in the target environment.
Record contradictions as `drift` or `gated` until resolved. Report gaps and
the next safe step. A ledger entry alone does not deliver a handoff. Preserve
the selected handoff's destination, disclosure and acceptance requirements.
