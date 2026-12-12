# Operations and rollback

This reference governs production actions. Adapter scripts remain read-only
until a reviewed run report and run-bound approval exist.

## Run directory

Use a directory outside all indexed workspaces:

```text
~/openclaw-memory-migrations/<run-id>/
├── state.json
├── preflight.json
├── backup.json
├── export/
├── canonical/
├── staged-memory/
├── reports/
└── rollback/
```

Protect it as sensitive data. Canonical records can contain personal memory.

The final render output directory must not already exist. The renderer builds
all files in a private sibling directory and publishes the completed tree with
one atomic rename. An interruption may leave an unpublished dot-prefixed
temporary directory, but never a partially published render tree.

## Verified backup gate

Prefer the installed official backup CLI and its online SQLite snapshot logic.
Do not copy live SQLite, WAL, SHM, or journal files as a backup.

Accept a full archive only when:

1. process exit is zero;
2. machine-readable output says `verified: true`;
3. the exact reported archive exists;
4. `sha256sum -c` succeeds;
5. configured external agent roots are covered by the manifest.

Keep backup destinations outside the state directory to avoid recursive
archives. Treat credentials in full archives as production secrets.

Default LanceDB storage beneath `~/.openclaw` is normally covered by the state
asset. A custom `dbPath` outside included state/workspace/agent roots is not
guaranteed to appear in the archive manifest. Inventory it separately and use
a conservative quiesced copy because crash-consistent live LanceDB backup
semantics are undocumented.

## Staged configuration

Never edit production JSON in place with regex or partial text replacement.

1. Read and parse the current configuration.
2. Write a temporary candidate.
3. show a redacted structural diff;
4. validate the candidate with the installed CLI;
5. record hashes of current and candidate;
6. request the run-bound approval;
7. immediately before replacement, ensure the current hash still matches.

Do not hard-code provider URLs, API keys, service names, or agent lists.

## Service-owner rule

Discover the actual supervisor before restart. A CLI reporting a user service
does not prove that the live Gateway is user-scoped. Record the listening PID,
process cgroup, systemd FragmentPath/DropInPaths, and effective ExecStart.

For remote cutovers, start the cutover and rollback monitor outside the Gateway
cgroup so it survives the restart.

## Cutover gates

The CLI does not perform this procedure. It does not change
`plugins.slots.memory`, restart OpenClaw, or disable plugins. An operator
follows the checklist by hand after reviewing dry-run evidence.

Proceed only when all are true:

- verified backup and manifest SHA recorded;
- export/canonical/rendered counts reconcile;
- every source scope is represented;
- generated Markdown was reviewed;
- provenance and retrieval probes are defined for each affected agent/workspace;
- known quarantined source material is excluded from staging pending owner review;
- baseline exists;
- source backend remains recoverable;
- old and new dreaming writers cannot overlap;
- approval matches action and run ID.

After changing the slot, verify in this order:

1. Gateway process and health endpoint;
2. expected OpenClaw/runtime versions;
3. memory-core loaded and owns the slot;
4. channels return to runtime healthy state;
5. FTS, vector extension, embedding provider, and dimensions;
6. per-agent indexed files/chunks;
7. effective automatic-context exclusions for required curated files;
8. expected-path retrieval, baseline recall, and source-only probes.

When text and machine-readable memory status disagree during an indexing
debounce window, preserve both observations, wait for the documented quiet
period, and use the installed version's settled machine-readable status for
automation. Treat this as an upstream status-interface limitation, not proof
that the migrator changed the index incorrectly.

Do not use `memory reset`, delete SQLite, or apply promotion as a generic fix.

## Memory provenance checks

The migrator's Markdown comments identify source records. They do not carry
OpenClaw runtime trust. Keep these checks separate in the run report:

1. **Automatic context:** before and after the operator's cutover, use the
   installed OpenClaw's supported diagnostics without repair options. Record
   core/plugin version, agent/workspace, checked paths, and current exclusion
   findings for required curated files. If the active backend or diagnostic
   cannot check a required path, record `not verified` and why. A zero doctor
   exit code alone is not evidence that a specific path was checked.
2. **Index:** record the settled per-agent index state. A completed index build
   or matching file/chunk counts do not prove that a particular fact is
   retrievable.
3. **Retrieval:** for each affected agent, search for preselected facts from
   representative daily and imported files after indexing settles. Check the
   returned paths against the planned paths. A result from a different source
   does not pass, and a search hit does not prove automatic context inclusion.

On OpenClaw 2026.12.7, a stored hash mismatch is handled differently for
curated files and ordinary Markdown under `memory/`. Do not infer the
effective classification from raw row totals, timestamp order, or the absence
of a root-file warning. See the [version notes](compatibility.md#memory-provenance).

Before staging, leave known quarantined source material out pending owner
review and document the exclusion in reconciliation; never silently drop it.
If a required target check fails or remains unverified, record the blocker
and do not mark the cutover successful. Do not edit bytes to change trust,
modify the provenance store, or run an unsupported trust command. Recovery
belongs to the operator using documented features of the installed OpenClaw
version. Keep memory text, queries, and raw diagnostic output private.

For a synthetic checklist walk-through, use a root `MEMORY.md`, a daily file
`memory/2026-01-01.md`, and an import `memory/imports/example/durable.md`.
With no effective root exclusion, settled indexes, and both searches returning
the expected paths, these provenance checks pass. With the same index counts
and a zero doctor exit, a search that returns only a different path fails the
retrieval check. If the doctor check did not cover the root file, that check is
unverified even if both searches succeed. These examples test the acceptance
rules, not the live OpenClaw classifier.

## Rollback

Prepare rollback before cutover:

- original config and SHA;
- source plugin enablement and slot;
- old dreaming job IDs and states;
- actual service-owner restart command;
- source stats command and expected counts;
- baseline queries;
- long-term memory files that promotion could modify.

This checklist establishes **rollback readiness** only. Report a **rollback
rehearsal** only when the restore, restart, source-count validation, and recall
checks below were actually executed. Never infer a rehearsal from the presence
of backups or a plausible recovery path.

Rollback restores the configuration/slot and source writer, restarts through
the service owner, verifies source counts, then reruns the baseline. Preserve
new daily Markdown created after cutover; restore only files proven to have
been rewritten incorrectly.

Rollback never deletes staged imports or target indexes. Mark the run
`ROLLED_BACK` with evidence.

## Soak

Recommended default: seven days.

Daily checks:

- all agents have complete, healthy indexes;
- representative recall remains above its accepted baseline;
- channels pass actual inbound/outbound tests;
- only the intended dreaming writer runs;
- promotion diffs do not remove durable facts;
- duplicate growth and retrieval latency remain bounded.

Keep the source database cold for at least 30 days after retirement.
