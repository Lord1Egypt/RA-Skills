---
name: aegis-html-ledger
description: Use when a project needs an ISA.md, verifiable success criteria, a local progress dashboard, recovery after interruption or a report on why the plan changed. Skip unrelated Markdown edits and one-off answers.
---

# Aegis Ledger

Use one ISA.md as the project record. Generate both local views beside it.
For a new ISA, an extension, an interruption or a close, follow the
[authoring and recovery guide](references/isa.md). Keep a quick fix small.
If it changes an existing criterion, update that criterion once after verification.

## Refresh the view

Resolve scripts from this skill. PROJECT is the directory containing ISA.md.
Record meaningful changes in the source and refresh after each checkpoint.
For a risky operation, record its identity and read-only check before dispatch.

```sh
python3 -B scripts/ledger.py PROJECT
python3 -B scripts/ledger.py PROJECT --check
python3 -B scripts/ledger.py PROJECT --audit
```

Open aegis-web.html for the offline Blood UI or ledger.html for the portable
script-free view. Links inside a criterion identify the exact ISA revision.
For a revision comparison, choose the earlier interactive file in O que mudou.
In Decisões, Comentar esta decisão prepares a local draft. Copy it before reload.
Treat feedback as a review, never as authorization.
On OpenClaw, use the actual agent workspace. Preserve any native ISA.html.
If no authorized writer is available, mark the checkpoint unsaved.
In an authorized Control UI,
show_widget can display a small summary from `--summary`. On an authorized Mac node the Canvas panel can
open both files from its session folder. In Hermes Desktop open Files, then
aegis-web.html in Preview. Otherwise provide the local paths. Never
assume a remote path is visible on the user's device, upload the pages or
start a server just to display them.

The check compares both views with the current source. The audit flags conflicts
and pending operations. Investigate them before reporting completion. For
repeated edits, use `--watch` during the session and stop it when done. If a
refresh fails, keep the old view unverified and read the ISA. Never overwrite
a manual view or replace an unfamiliar source.

## Resume

Use `--json` for the local record, full-file SHA-256 and verified Git reference
when available. Include the authorized ISA reference and digest in
`continuity-handoff`. On receipt run `python3 -B scripts/ledger.py PROJECT --resume SHA256`
with that digest. Reconcile a changed source or pending operation on the actual
target before proceeding. No command in the ISA executes automatically.

## Location and ownership

- Keep the HTML view in the project. Local-only operation is complete and supported.
- Make an iCloud or other cloud copy only when the operator's authorization covers this project's records, the destination account and folder, and the content being copied. Reuse that authorization while its scope still applies; choosing this skill alone does not authorize a cloud transfer.
- If that authorization is absent, keep the ledger local and record cloud sync as not enabled. A missing optional cloud copy must not block ordinary project work or a local handoff.
- Keep credentials, tokens, private conversations, personal records, and restricted project content out of cloud copies. Use authorized summaries and artifact references; do not copy referenced files or full transcripts by implication. Project disclosure restrictions take precedence over sync convenience.
- Reuse the active project or work-slice ledger. Do not create another ledger for every turn, command, or helper session.
- Refresh an authorized cloud copy only from the verified local view. Preserve the source revision.
- When cloud sync is enabled, keep the destination, authorized content scope, checkpoint, and freshness explicit. If copying fails or lags, preserve the project record and report the gap. A local copy does not prove propagation to other devices.
- Keep the ledger dependency-light. Treat it as execution and handoff state, not project canon unless explicitly promoted.

## Evidence

Include references to the work and its evidence. Distinguish the last
confirmed result from pending checks, plan conflicts and work in progress.

Label actions as intended, in progress, completed, failed or unverified.
If a session fails during an action, a replacement agent must recheck its
actual outcome before repeating it. Do not mark an intended result as achieved.

## Handoff compatibility

Use the current ledger as an input to the selected handoff skill. Reference
existing artifacts rather than duplicating their contents. Keep that skill's
output location, disclosure rules, delivery, and acceptance checks:

- For a fresh session, reference the ledger in `continuity-handoff`. Preserve identity, acknowledgement, Recall, Project Binding and acceptance checks. A current ledger alone cannot satisfy them.
- For a draft prompt, use OpenClaw’s native `handoff` or `openclaw-handoff` elsewhere. Respect its portability and path restrictions.
- For a shared Gateway session, use `team-handoff` or `openclaw-team-handoff` elsewhere. Verify the destination can access the references through the authorized transport.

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

Use this for ongoing project execution, not standalone ceremony for a tiny
one-shot answer. This skill maintains execution state. It does not define CoS organization or
require `aegis-communication-discipline`; the ledger stays current whether or
not that optional communication skill is in use. Selected handoff skills keep
their own invocation and authorization boundaries.
