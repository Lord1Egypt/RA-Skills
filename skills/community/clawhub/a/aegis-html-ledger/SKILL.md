---
name: aegis-html-ledger
description: Use when an OpenClaw project needs an ISA.md, a local progress dashboard, evidence checks or recovery after interruption. Skip one-off answers and unrelated edits.
---

# Aegis Ledger

Use the project's ISA.md as its record. Follow the [ISA guide](references/isa.md)
when authoring, extending, recovering or closing work. Update an existing
criterion once at the end of a quick fix. Skip a new file for a one-off.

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

- Keep ISA.md and its generated ledger.html in the project. Preserve any native ISA.html. Local-only operation is complete and supported.
- Make an iCloud or other cloud copy only when the operator's authorization covers this project's records, the destination account and folder, and the content being copied. Reuse that authorization while its scope still applies; choosing this skill alone does not authorize a cloud transfer.
- If that authorization is absent, keep the ledger local and record cloud sync as not enabled. A missing optional cloud copy must not block ordinary project work or a local handoff.
- Keep credentials, tokens, private conversations, personal records, and restricted project content out of cloud copies. Use authorized summaries and artifact references; do not copy referenced files or full transcripts by implication. Project disclosure restrictions take precedence over sync convenience.
- Reuse the active project or work-slice ledger. Do not create another ledger for every turn, command, or helper session.
- Update the ISA first, then regenerate the local view before any authorized copy. Identify ISA.md as the source.
- When cloud sync is enabled, keep the destination, authorized content scope, checkpoint, and freshness explicit. If copying fails or lags, preserve the project record and report the gap. A local copy does not prove propagation to other devices.
- Keep the ledger dependency-light. Treat it as execution and handoff state, not project canon unless explicitly promoted.

## Generate and check

Run on the host that can access the approved project and the skill. Set
PROJECT to the directory containing ISA.md. Use Python 3.10+.

```sh
python3 -B "{baseDir}/scripts/ledger.py" "$PROJECT"
python3 -B "{baseDir}/scripts/ledger.py" "$PROJECT" --check
python3 -B "{baseDir}/scripts/ledger.py" "$PROJECT" --audit
```

Generate after meaningful changes. The check tests freshness. Audit flags
inconsistent progress, missing verification references and pending actions.
If execution is unavailable, read ISA.md and report the view as unverified.
Never overwrite a manual ledger. Use `--json` privately for the source hash,
or `--summary` for counts without project text.

Before a risky operation, record its identity and how to inspect its outcome.
Pass the authorized source reference and digest through Continuity Handoff.
On receipt use `--resume SHA256` with that digest. Reconcile mismatches and
inspect unresolved operations on the target before considering a retry.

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
