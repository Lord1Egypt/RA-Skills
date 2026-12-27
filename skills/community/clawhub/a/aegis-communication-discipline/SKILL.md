---
name: aegis-communication-discipline
description: "Use when the user requests fewer project updates in OpenClaw. Keep routine progress in the project record and surface decisions, blockers, new evidence and handoff outcomes."
user-invocable: true
disable-model-invocation: true
---

# Aegis Communication Discipline

Compare the current checkpoint with the last update the recipient received.
Use the existing ISA when available. What changed for them?

| Since the last update | Action |
|---|---|
| Same blocker, risk, decision and expected result | Record the check only. Send nothing, even after several more failures. |
| New risk, changed plan, decision needed or evidence changes the outcome | Report the change and its consequence. |
| Blocker cleared | Say what now works and what verified it. |

An explicit status request, a required update, completion or a handoff takes
precedence. If you cannot verify what was delivered, check the conversation
before assuming a blocker was reported. A changed timestamp or retry count
alone adds no news. Ask for help only when the evidence shows that the
recipient needs to act.

Start a task with `/skill aegis-communication-discipline Report only decisions, blockers and changes to the result while you work on this release.`

Apply this mode to the requested work. Respect the channel's reporting
requirements and any explicit requests for progress.

- Give one short opening update for substantial work. Explain the outcome
  you're checking and any assumption that could change it.
- During execution, report changes that affect the user. Examples include a
  blocked step, a scope change, a finding that changes the plan, new proof or
  a handoff that another agent actually accepted.
- Keep routine commands and evidence in the active project record. If the
  user selected `aegis-html-ledger`, update its checkpoint even when no chat
  update is due. Without a writable record, carry forward a concise resume
  point in the authorized conversation. Never imply a file was written.
- Label uncertain or conflicting evidence. Preserve the project's labels
  when used, including `validated`, `partial`, `canonical`, `superseded`,
  `unresolved`, `gated` and `drift`. Correct concrete mistakes plainly.
- For a blocker, give the failing operation, evidence, remaining work and
  smallest intervention. Continue independent work where possible.
- Close with the verified result, any remaining limit and who owns the next
  step. A sent request, a received reply and a verified result are different.

Reply in the current conversation unless another destination is authorized.
A group channel may have a wider audience than the project. Leave private
logs, paths and conversation excerpts out of shared updates. This mode does
not authorize another message, cloud sync or a new handoff.
