# OpenClaw Memory Migrator

**Move the memory. Keep the proof.**

A safety-gated OpenClaw Skill and CLI toolkit for moving authoritative memory
from LanceDB Pro, official LanceDB list captures, QMD, or Markdown into
`memory-core`.

Memory migrations can truncate exports, miss scopes, duplicate content, and
leave no proof that recall or rollback still works. This toolkit makes those
risks visible with dry-run manifests, count/ID/hash reconciliation, reviewable
Markdown staging, and approval-gated local writes. Production cutover is a
manual checklist and is not automated.

[中文说明](README.zh-CN.md)

## Why

Changing a memory backend is not a file-copy problem. A trustworthy migration
must prove what was exported, avoid transferring incompatible vectors, protect
credentials, preserve rollback, and compare recall before retiring the source.

This project gives users returning from third-party memory backends to
OpenClaw's official memory-core a safer, verifiable, and practical migration
path.

OpenClaw Memory Migrator supplies that control plane:

- versioned, inspectable JSONL interchange records;
- source-aware count, ID, hash, and duplicate audits;
- memory-core Markdown rendering without rewriting `MEMORY.md`;
- run-bound approval tokens for local output writes;
- persistent run state and a manual rollback checklist;
- a reproducible recall benchmark workflow;
- no direct writes to OpenClaw SQLite internals.

## Support status

- Stable: version-gated memory-lancedb-pro JSON capture
- Stable: Markdown and QMD-owned Markdown
- Beta: official `memory-lancedb` `ltm list` JSON wrapped in the versioned
  per-agent capture manifest
- Target: memory-core through Markdown and official indexing

Opaque database parsing, vector copying, and automatic deletion are not
supported.

Important: memory-lancedb-pro v1.1.0-beta.10 `export` is capped at 1,000
records. The operator workflow must compare every scoped export with fresh
stats and paginate `list --offset` when required.

## Try the bundled sample first

From the installed or unpacked Skill directory, run the same command in
PowerShell, macOS, or Linux:

```text
node examples/quickstart.js
```

Requires Node.js 22+, but no running OpenClaw, network connection, or real
export. The script runs `preflight`, `normalize`, `audit`, and `render` using
the [bundled synthetic export](examples/lancedb-pro.json). Expect two normalized
and audited records, previews for `2026-01-02.md` and `durable.md`, and
`"writes": "none"`. No migration artifacts are kept.

Starting with 1.0.8, the [GitHub release](https://github.com/airbing11/openclaw-memory-migrator/releases/latest),
[ClawHub listing](https://clawhub.ai/skills/memory-core-migrator),
[SkillHub listing](https://skillhub.cloud.tencent.com/skills/user_2eb03758/openclaw-memory-migrator),
and `node bin/openclaw-memory-migrator.js --version` use the same version
number. GitHub tags add a `v` prefix. Use these channels to check whether a
third-party mirror is up to date. On ClawHub the install slug is
`memory-core-migrator`; the package name is `openclaw-memory-migrator`.
Use `openclaw skills install memory-core-migrator` to install from ClawHub,
then `openclaw skills info memory-core-migrator --json` to locate the Skill directory.

## Quick start with your own export

Choose the route before exporting:

- **LanceDB Pro:** follow the scoped export and reconciliation recipe below.
- **QMD upgrade without changing the source Markdown:** use the installed
  OpenClaw's [official QMD migration guidance](https://docs.openclaw.ai/concepts/memory-builtin#migrating-from-qmd).
  There is no need to re-import the same Markdown through this tool.
- **Existing Markdown to transform:** use the `markdown` adapter on explicit
  file copies. This tool never rewrites an existing root `MEMORY.md`.

```bash
node bin/openclaw-memory-migrator.js --help
mkdir -p canonical reports staged-memory/imports
node bin/openclaw-memory-migrator.js preflight \
  --input export/global.json \
  --input export/main.json \
  --output canonical/memory-records.jsonl
node bin/openclaw-memory-migrator.js normalize --dry-run \
  --adapter lancedb-pro \
  --input export/global.json \
  --input export/main.json \
  --expected-total <trusted-snapshot-total> \
  --output canonical/memory-records.jsonl
# After an approved normalize --apply writes canonical JSONL:
node bin/openclaw-memory-migrator.js audit --dry-run \
  --adapter canonical-v1 \
  --input canonical/memory-records.jsonl
node bin/openclaw-memory-migrator.js render --dry-run \
  --adapter canonical-v1 \
  --input canonical/memory-records.jsonl \
  --output staged-memory/imports/lancedb-pro
```

Commands default to local, non-destructive transformations. `--dry-run` is an
explicit alias for that default and conflicts with `--apply`. Read
[`SKILL.md`](SKILL.md) before production use.

Recall comparisons follow
[`docs/benchmark-methodology.md`](docs/benchmark-methodology.md).
See also the [FAQ](docs/faq.md) and [operator recipes](docs/recipes.md).

## Safety model

- Owner-only execution
- Dry-run first
- Verified backup before writes
- Approval bound to action and run ID
- Stop on drift or count mismatch
- Reports stored outside indexed memory paths
- Source data retained through the rollback window

See [`references/operations.md`](references/operations.md) and
[`SECURITY.md`](SECURITY.md).

## Repository status

Use synthetic fixtures or a copied export first. Production cutover remains
operator-reviewed.

## Evidence, not promises

An anonymized run reconciled 1,533 exported and canonical records and produced
29 staged Markdown files. Its 8/8 Hit@5 result was a post-migration health
check, not a paired before/after benchmark; its retained recovery artifacts
proved rollback readiness, not a rollback rehearsal. The approximate audit
also stopped at 10,000 of 1,174,211 candidate pairs. See the bounded
[dogfood evidence](docs/dogfood-2026-09-18.md); none of these observations is a
guarantee for other installations.

## Feedback

We are looking for anonymized dry-run counts from supported sources, not
raw memory. Use the Issue Forms:

- [Anonymized dry-run report](https://github.com/airbing11/openclaw-memory-migrator/issues/new?template=dry-run-report.yml)
- [Compatibility bug](https://github.com/airbing11/openclaw-memory-migrator/issues/new?template=compatibility-bug.yml)

Do not attach exports, JSONL, screenshots, hostnames, or memory text. See
the [operator recipes](docs/recipes.md#privacy-redline) for privacy redlines.

## Development

```bash
npm test
npm run check
```

## License

The GitHub source repository is MIT licensed; see [LICENSE](https://github.com/airbing11/openclaw-memory-migrator/blob/main/LICENSE).
The Skill copy distributed through ClawHub is MIT-0 under ClawHub's publishing
terms.
