---
name: openclaw-memory-migrator
description: Safely migrates OpenClaw memory from LanceDB Pro, official LanceDB list captures, QMD, or Markdown into memory-core. Use when an owner asks to migrate, audit, deduplicate, benchmark, cut over, or roll back an OpenClaw memory backend.
disable-model-invocation: true
metadata:
  openclaw:
    emoji: "🧠"
    requires:
      bins:
        - node
        - openclaw
---

# OpenClaw Memory Migrator

Move the memory. Keep the proof.

Use this Skill when an owner wants a safer, verifiable, and practical path
from a third-party memory backend back to OpenClaw's official memory-core.

## Safety rules

1. Run only in an authenticated owner DM, Control UI, or local operator shell. Refuse execution from group or channel chats.
2. Default to read-only discovery. Every CLI command, including `run-init` and
   `approve`, is dry-run unless `--apply` is set. `--dry-run` is an explicit
   alias and conflicts with `--apply`. `run-init --apply` writes only a local
   run-state file. `approve --apply` issues one local token. Neither writes
   memory, exports, or OpenClaw databases.
3. Never copy source vectors into memory-core SQLite. Export authoritative text and metadata, then let memory-core rebuild derived indexes.
4. Never delete a source database, SQLite file, WAL/SHM sidecar, Markdown file, or backup.
5. Before writes, require a verified OpenClaw backup and a run-bound approval:
   `APPROVE <ACTION> <RUN_ID>`.
6. A previous approval, an approval for another action, or an approval from another run is invalid.
7. Stop on count, ID, hash, scope, agent, configuration, or capability drift.
8. Keep state and reports outside indexed memory paths.
9. Do not enable two dreaming writers during cutover.
10. Do not publish logs or fixtures containing user memory, credentials, channel IDs, or personal data.
11. Do not automate production cutover. Do not change `plugins.slots.memory`,
    enable or disable memory plugins, restart the Gateway, or retire a backend.
    This CLI does not perform those steps. Hand the operator the manual checklist
    and stop.

## Supported paths

- Stable: memory-lancedb-pro JSON capture to memory-core Markdown.
- Stable: Markdown or QMD-owned Markdown to memory-core Markdown.
- Beta: captured official memory-lancedb `ltm list` JSON to memory-core Markdown
  (requires the installed `@openclaw/memory-lancedb` plugin; bare OpenClaw has
  no `ltm` command).
- Unsupported: direct opaque LanceDB database parsing, vector transfer, arbitrary backend-to-backend sync.

Read [references/compatibility.md](references/compatibility.md) before selecting an adapter.
For operator questions and copyable workflows, see
[docs/faq.md](docs/faq.md) and [docs/recipes.md](docs/recipes.md).
Compatibility refresh notes:
[docs/compatibility-matrix-2026-11-11.md](docs/compatibility-matrix-2026-11-11.md).

## Invoke the CLI

From the installed or unpacked Skill directory, try the bundled synthetic
export first. It requires Node.js 22+ but no OpenClaw instance or real memory.

```text
node examples/quickstart.js
```

Expect two normalized and audited records, two preview file names, and
`"writes": "none"`. The helper does not run with `--apply`.

For ClawHub installs, `openclaw skills info memory-core-migrator --json`
locates the Skill directory. Run `node bin/openclaw-memory-migrator.js --help`
there for CLI options, or `node bin/openclaw-memory-migrator.js --version` to
compare with the official listings linked in [README.md](README.md).

The ClawHub slug is `memory-core-migrator`; the Skill/package id remains
`openclaw-memory-migrator`.

These commands execute only the JavaScript already in this package. They do
not download code. Reviewable sources:

- [bin/openclaw-memory-migrator.js](bin/openclaw-memory-migrator.js)
- [lib/cli.js](lib/cli.js)
- [lib/state.js](lib/state.js)
- [lib/operations.js](lib/operations.js)

## Workflow

### 1. Discover

Resolve rather than assume:

- OpenClaw version and executable path
- state directory, agents, workspaces, memory slot
- source plugin version and CLI help
- source scopes and record counts
- memory-core availability
- whether `openclaw ltm` exists (official LanceDB plugin only)
- embedding provider/model/dimensions
- dreaming jobs and maintenance window
- free disk and backup destination

Run preflight against explicit export files. Keep the surrounding run directory
outside the workspace:

```bash
node bin/openclaw-memory-migrator.js preflight \
  --input export/global.json \
  --output canonical/memory-records.jsonl
```

If a required capability is unknown, stop. Do not invent a command.

For each affected agent/workspace, record the installed version and any
current memory-provenance exclusions visible through supported read-only
diagnostics. An unavailable check is not a pass. Keep known quarantined
source material out of staged imports pending owner review.

### 2. Back up

Use the current OpenClaw backup CLI. A backup is accepted only when:

- command exit is zero;
- JSON reports `verified: true`;
- the exact returned `archivePath` exists;
- SHA-256 is recorded and verifies.

Also inventory source databases and configured agent roots. Follow
[references/operations.md](references/operations.md).

### 3. Export read-only

Select one adapter:

```bash
node bin/openclaw-memory-migrator.js normalize --dry-run \
  --adapter lancedb-pro \
  --input export/global.json \
  --input export/main.json \
  --expected-total <trusted-snapshot-total> \
  --output canonical/memory-records.jsonl
```

For LanceDB Pro, inspect `memory-pro export --help` and export every non-empty
scope separately. Set an explicit limit only when that installed version
supports it. `memory-lancedb-pro` v1.1.0-beta.10 export is capped at 1,000
records; when a scope exceeds the detected cap, paginate `memory-pro list`
with `--limit` and `--offset`. Exported totals must equal the immediately
preceding scoped stats.

For QMD and Markdown, migrate the authoritative Markdown rather than QMD's
derived index. OpenClaw 2026.9.x retired QMD backend configuration, so use the
official Doctor migration where applicable rather than restoring legacy QMD
keys. Official LanceDB has no export command in verified 2026.9.x releases;
capture `openclaw ltm list --agent <id>` for every agent and wrap each array in
the versioned `lancedb-official-list-beta` manifest documented in
`references/compatibility.md`. Never reverse-engineer a live database.

### 4. Audit

```bash
node bin/openclaw-memory-migrator.js audit --dry-run \
  --adapter canonical-v1 \
  --input canonical/memory-records.jsonl
```

The approximate scan scores token-Jaccard candidates. It does not run
character-level edit distance on every pair. `--max-comparisons` (default
10000) bounds how many of those candidates are scored.

Require:

- source/export/canonical non-empty counts reconcile;
- source IDs reconcile where the source supplies IDs;
- no silent empty-text drops;
- exact duplicates and approximate duplicate groups are reported;
- secret-like metadata is rejected or redacted.

Always inspect `completeness`, `approximate_comparisons.coverage`,
`approximate_comparisons.pair_space`, `coverage_statement`, and `warnings`.
`approximate_audit_complete: true` means every token-Jaccard candidate that
could meet the threshold was scored. It does not mean every pair was compared
with edit distance. A truncated scan is not evidence that unscored candidates
are unique. Use `--require-complete-approximate` when that candidate scan must
finish. Normal JSON remains on stdout; warnings and errors remain on stderr.
Callers that need structured errors can add `--json-errors`.

Deduplication is report-only. Never delete automatically.

### 5. Render for memory-core

```bash
node bin/openclaw-memory-migrator.js render --dry-run \
  --adapter canonical-v1 \
  --input canonical/memory-records.jsonl \
  --output staged-memory/imports/<source>
```

Render durable records separately from dated records. Do not append imports
directly to root `MEMORY.md`. Review generated Markdown before cutover.

### 6. Establish recall baseline

Create at least eight owner-approved queries covering:

- durable identity or preference
- recent event
- source-only fact
- multilingual/CJK phrase
- operational rule
- channel or agent-scoped fact

Record top-k source, score, latency, and expected evidence. Never index the
evaluation report as memory. Follow
[`docs/benchmark-methodology.md`](docs/benchmark-methodology.md).

### 7. Manual production cutover (not automated)

Production cutover is not automated. This CLI has no cutover command. It does
not change `plugins.slots.memory`, enable or disable plugins, restart the
Gateway, build live indexes, or retire a backend. There is no cutover,
rollback, promotion, or retirement approval command, and those phrases are not
`--approval` tokens.

Do not perform those production changes on behalf of this skill. Re-run
preflight after any material change. If the evidence drifted, stop. Give the
operator this checklist and [references/operations.md](references/operations.md),
then stop:

1. Record the proposed configuration diff, affected agents, backup SHA,
   manifest SHA, baseline, rollback notes, and maintenance window in the run
   report.
2. Confirm a verified backup, reconciled counts, reviewed Markdown, a recall
   baseline, and that old and new dreaming writers cannot run together.
3. The operator, outside this CLI, may enable memory-core, disable the old
   writer, change the single memory slot, and restart through the verified
   service owner.
4. The operator confirms Gateway health, memory-core slot ownership, channel
   health, and per-agent index builds. Separately check effective automatic
   context exclusions for required curated files, and verify that searches
   find the expected daily and imported paths. See the
   [provenance checks](references/operations.md#memory-provenance-checks).
5. The operator runs the baseline and source-only probes.
6. If a required provenance or retrieval check fails or cannot be verified,
   do not mark the cutover successful. Record the blocker for the operator.
   If health or recall fails, the operator follows the rollback checklist in
   `references/operations.md`. This skill does not execute rollback.
7. Soak and retirement stay manual. Keep source data in place for the declared
   rollback window. Do not uninstall plugins from this skill.

## Report contract

Every phase report includes:

- run ID, phase, timestamps, host fingerprint
- versions, adapter, agents, scopes
- backup path and SHA-256
- source/export/canonical/rendered counts
- duplicate and rejected-record counts
- slot, indexing, channel, and recall status
- per-agent/workspace automatic-context exclusion and expected-path retrieval
  results, recorded separately from index status
- rollback readiness, and separately whether a rollback rehearsal was executed
- exact next approval or blocker

Never describe a partial or unverified result as successful.
