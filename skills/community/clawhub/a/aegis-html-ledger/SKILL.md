---
name: aegis-html-ledger
description: "Use when an OpenClaw project needs a durable local HTML checkpoint. Capture decisions, evidence and the exact next action for another session, with optional authorized cloud copies."
user-invocable: true
disable-model-invocation: true
---

# Aegis HTML Ledger

If an issue or checkpoint already owns the facts, build the view from that
record. Link back to its revision. When the owner or next action changes,
refresh the view and compare those fields with the source. If refresh
fails, mark the view stale. For a standalone ledger, keep the facts here.

Maintain a current execution record so another agent can resume the work if the
active session fails or becomes unavailable.

## Start in OpenClaw

Use `/skill aegis-html-ledger Keep a local checkpoint for this project and show me where another session can resume.`

Identify the workspace visible to the agent doing the writing. A path on the
Gateway can differ from a path on the user's device. Check the project's
existing ledger before choosing a new file. If the session has no authorized
writer, provide the checkpoint in chat and mark the file as unsaved.
Do not start a web server or publish a dashboard just to display a local file.

Keep the HTML self-contained. Escape project text, filenames and tool output.
Use a short status line, current work, evidence and next action. Reopen the
file after a write and check the visible result when a viewer is available.
Report the path on the actual host, whether the change persisted and whether
the next agent can reach it. A readback on one machine proves only that copy.

## Location and ownership

- Keep the primary HTML ledger in the project. Local-only operation is complete and supported.
- Make an iCloud or other cloud copy only when the operator's authorization covers this project's records, the destination account and folder, and the content being copied. Reuse that authorization while its scope still applies; choosing this skill alone does not authorize a cloud transfer.
- If that authorization is absent, keep the ledger local and record cloud sync as not enabled. A missing optional cloud copy must not block ordinary project work or a local handoff.
- Keep credentials, tokens, private conversations, personal records, and restricted project content out of cloud copies. Use authorized summaries and artifact references; do not copy referenced files or full transcripts by implication. Project disclosure restrictions take precedence over sync convenience.
- Reuse the active project or work-slice ledger. Do not create another ledger for every turn, command, or helper session.
- Update the project ledger first, then refresh an authorized cloud copy from that checkpoint. Identify the project ledger as the primary record.
- When cloud sync is enabled, keep the destination, authorized content scope, checkpoint, and freshness explicit. If copying fails or lags, preserve the project record and report the gap. A local copy does not prove propagation to other devices.
- Keep the ledger dependency-light. Treat it as execution and handoff state, not project canon unless explicitly promoted.

## Current work and resume state

Keep the ledger current throughout execution, not only at turn completion or
handoff. Before starting a work unit or an action that changes project state,
record what is about to run, its scope, and the last confirmed state. Update
immediately when the active work, result, status, or plan changes.

The active checkpoint must make clear:

- what is being worked on now and what is still in progress;
- the last confirmed result, validation, and current state;
- changes made or needed to the plan, including contradictions and unresolved proof gaps;
- what remains and the exact next safe action for a replacement agent;
- references needed to locate the work and its existing artifacts.

Distinguish intended, in-progress, completed, failed, and unverified actions.
If a session fails during an action, a replacement agent must recheck its
actual outcome before repeating it. Do not mark an intended result as achieved.

## Handoff compatibility

Use the current ledger as an input to the selected handoff skill. Reference
existing artifacts rather than duplicating their contents. Keep that skill's
output location, disclosure rules, delivery, and acceptance checks:

- For `continuity-handoff`, include the latest verified checkpoint and next
  action. Confirm that the receiving session can read them and has acknowledged
  the work before reporting a successful transfer.
- For a team handoff or a remote Gateway, share only the authorized summary
  through the selected route. Check the recipient's access separately.
- If another handoff skill requires a temporary packet or restricts paths, keep
  that packet separate from the durable project file.

## Completion criteria

Another agent can identify the active work and resume point without rereading
the whole chat. The record distinguishes confirmed outcomes from interrupted
or unverified work. Cloud sync is either not enabled or has an authorized
destination, content scope, and known copy freshness.

## Red flags

- The active operation exists only in chat or the agent's context.
- An interrupted action is recorded as completed without checking its result.
- A cloud copy is made without project and destination authorization, or is stale but presented as current.
- HTML polish is treated as validation, or the ledger duplicates project canon.

## Boundary

The project record remains current even when the user requests fewer messages.
A ledger tracks execution. It changes neither project ownership nor the next
agent's access.
