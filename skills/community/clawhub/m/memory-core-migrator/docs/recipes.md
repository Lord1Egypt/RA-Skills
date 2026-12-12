# Operator recipes

These examples operate on copied exports. Keep the run directory outside every
OpenClaw indexed workspace.

## Reconcile multiple LanceDB Pro scopes

1. Use the installed plugin's stats command to record a count per scope.
2. Export or page each non-empty scope separately.
3. Normalize all captured files with an exact total:

```bash
node bin/openclaw-memory-migrator.js normalize --dry-run \
  --adapter lancedb-pro \
  --input export/global.json \
  --input export/main.json \
  --input export/other-scope.json \
  --expected-total 1533 \
  --output canonical/memory-records.jsonl
```

Do not treat a ±1 difference as automatically acceptable. Preserve before and
after source snapshots and explain any concurrent write explicitly.

## Read an approximate duplicate audit

The audit scores token-Jaccard candidates. It does not run character-level edit
distance on every pair. For `n` records, `pair_space` is the non-exact pair
count `n * (n - 1) / 2` minus exact-hash pairs. `total_candidates` is the
smaller set that could meet `--approximate-threshold`. `coverage` is
`performed / total_candidates`. A 1,533-record corpus finishes when that
candidate set is within `--max-comparisons` (default 10000), which is the
sparse case observed in the published dogfood run.

```bash
node bin/openclaw-memory-migrator.js audit --dry-run \
  --adapter canonical-v1 \
  --input canonical/memory-records.jsonl \
  --require-complete-approximate
```

Read `coverage_statement`. `approximate_audit_complete: true` means every
token-Jaccard candidate was scored, not that edit distance was computed.
Coverage below 1 is incomplete: unscored candidates are not evidence of
uniqueness. Raise `--max-comparisons` only to score the remaining candidates.

## Manual production cutover (not automated)

This CLI does not change `plugins.slots.memory`, enable or disable plugins,
restart OpenClaw, or retire a backend. There is no cutover command. After
dry-run evidence is reviewed, the operator follows this checklist by hand.
See `SKILL.md` and `references/operations.md`.

1. Record backup SHA, manifest SHA, reconciled counts, reviewed Markdown, and
   the recall baseline.
2. Confirm old and new dreaming writers cannot run together.
3. Outside this CLI, enable memory-core, disable the old writer, change the
   single memory slot, and restart through the verified service owner.
4. Confirm Gateway health, slot ownership, channels, and per-agent index builds.
5. Compare the before/after automatic-context exclusion findings for required
   curated files. Separately search for preselected facts and match the
   returned paths to the expected daily and imported files. A clean doctor
   exit, a completed index build, and a search hit are different signals.
6. Run the baseline. If a required check fails or remains unverified, record
   the blocker and do not mark the cutover successful. Follow the rollback
   checklist on a health or recall failure. Do not ask this CLI to roll back,
   promote, or retire plugins.

See [memory provenance checks](../references/operations.md#memory-provenance-checks).
Leave known quarantined source material out of staging pending owner review,
and record that exclusion in the reconciliation. Never use a Markdown edit or
a database change as a trust repair in this workflow.

On versions that report `stale: true` in search JSON, empty results from a
stale index are unverified, not evidence that the file is absent. Record the
warning and recheck after indexing settles. An index can be complete before
embedding readiness is checked. Keep `memory status --index` out of read-only
preflight: it can trigger reindexing. See the [OpenClaw CLI reference](https://docs.openclaw.ai/cli/memory).

## Consume machine-readable output safely

Normal JSON is written only to stdout. Warnings and errors go to stderr. Add
`--json-errors` when a caller needs `{code,message,next_action,details}`:

```bash
node bin/openclaw-memory-migrator.js audit \
  --adapter canonical-v1 \
  --input canonical/memory-records.jsonl \
  --json-errors >reports/audit.stdout.json 2>reports/audit.stderr.jsonl
```

Never merge streams before parsing JSON.

## Page a capped source export

Source pagination is an operator responsibility. Read the installed
plugin's `list --help`, use stable scope/limit/offset values, retain every page,
and verify no IDs are missing or duplicated after merging. The migrator does
not claim that page capture is an official plugin export.

## Error-to-action quick map

- `COUNT_MISMATCH`: recapture counts or correct `--expected-total`.
- `SCOPE_MISSING`: capture every scope or add the required manifest identity.
- `MANIFEST_INVALID`: regenerate and validate the source manifest.
- `AUDIT_INCOMPLETE`: increase `--max-comparisons`.
- `APPROVAL_INVALID`: repeat dry-run and issue a new action/run-bound approval.
- `OUTPUT_CONFLICT` / `SYMBOLIC_LINK`: choose a new regular output path.

## Privacy redline

Do not paste real memory, snippets, queries, exports, JSONL, audit files,
screenshots, hostnames, agent/channel IDs, private paths, tokens, or backup
hashes into issues or chat. Use synthetic fixtures to reproduce defects.
