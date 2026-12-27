---
name: migration-safety
description: >-
  Review a schema migration for production safety under live traffic — destructive operations (dropped/renamed columns or tables, type narrowing) gated behind expand-contract plans, lock-taking DDL flagged with the specific lock and its duration driver, the deploy-order contract checked both ways (old code on new schema during rollout, new code on old schema during rollback), backfills separated from DDL and batched, and a rollback path stated per migration. Never executes migrations or DDL. Use this skill whenever the user says "review this migration", "is this migration safe", "will this lock the table", "zero-downtime migration", "check the schema change", "expand and contract", "review the EF migration / alembic / prisma migrate diff", or "/migration-safety" — even if they don't name the skill. Distinct from sql-review (T-SQL antipatterns in procs); this reviews SCHEMA CHANGES against live traffic and deploys.
---

# Migration Safety

Review a migration for three failures: locks that block traffic, schema and code versions that can't coexist, and data destroyed with no way back. Judge it against the production deploy, where old and new code overlap, not against an empty dev database. On a greenfield schema with no production data most of this is N/A; say so in one line instead of producing the full report.

This skill reads files and reports. It never runs a migration, DDL or any other SQL (including `dotnet ef database update`), and never edits unprompted. When there are blockers, recommend that the author run the migration against a copy of the schema before merging.

## Workflow

### 1. Establish the context

- **Engine.** Lock behavior depends on it, so read it from the repo: the EF provider package in the `.csproj`, the Prisma `datasource` block, alembic's `sqlalchemy.url`, Rails' `database.yml`. The migration tool doesn't imply the engine. If the repo doesn't settle it, ask before making any lock claim.
- **Size and traffic.** Are the tables large or hot? Use evidence where there is some; otherwise state the assumption and which findings change if it is wrong.
- **Deploy order.** Does the migration run before the code deploys, or in the same release?
- **Runner.** Read its configuration before describing its behavior. Some wrap each migration in a transaction, which breaks `CREATE INDEX CONCURRENTLY`; some apply timeouts.

### 2. Check destructive operations

Dropped columns or tables, renames, type narrowing, nullable to `NOT NULL`, truncates, and data `DELETE`/`UPDATE`. Each is a **blocker** unless there is an expand-contract plan: add the new shape, dual-write or backfill, move the readers, then drop the old shape **in a later release** once the old code is gone.

A rename counts as a drop plus an add, because the old code keeps running during rollout. Updating the ORM in the same PR doesn't change that. If the deploy has real downtime, a one-step rename is fine; name that assumption.

### 3. Check locks

Name the operation, the lock, what drives its duration (table size, write rate) and the non-blocking alternative. "Might be slow" is not a finding.

| Operation | Non-blocking form |
| --- | --- |
| Index creation | Postgres: `CONCURRENTLY`, outside a transaction. SQL Server: `ONLINE = ON`, if the edition allows it. |
| `NOT NULL` on an existing column | Postgres: `ADD CONSTRAINT ... NOT VALID`, then `VALIDATE`. |
| Foreign key | Postgres: `NOT VALID`, then `VALIDATE`. |
| Type change that rewrites the table | Expand-contract with a new column. |
| MySQL DDL on a big table | An online DDL strategy. |

Don't flag what is free: on Postgres 11+ adding a column is metadata-only, even `NOT NULL` with a constant default. On SQL Server a nullable column is too, but the `NOT NULL` with default case is metadata-only in Enterprise edition and rewrites every row in the others, so check the edition. For DDL on a hot Postgres table, recommend `lock_timeout` and `statement_timeout` where the runner supports them, so that a blocked migration fails instead of queueing traffic behind it.

### 4. Check deploy order both ways

- **Rollout:** old code runs on the new schema. Added `NOT NULL` without a default, dropped columns and renames break it.
- **Rollback:** old code meets rows the new code wrote.
- If new code requires the migration to have run, the order matters; say so.

Trace both directions in the application code. Search for the column name and the ORM-mapped name, since the raw name alone can return nothing, and quote the patterns searched before calling anything unreferenced. If the application code isn't available, write "deploy-order contract not traced — application code not provided" and tag both directions `assumed`.

### 5. Check backfills

A backfill inside the DDL transaction, or one `UPDATE` over a large table, holds locks for a long time and can't resume. Recommend a nullable column first, then a separate batched and resumable job, then the constraint in a later migration. A backfill of a small, bounded table (about 10k rows or fewer, or seeded in the same diff) is fine. If you can't bound the row count, treat the table as large and tag the assumption.

### 6. State the rollback, per migration

Read the down-migration; its existence proves nothing. The verdict is one of:

- **reversible**: the down exists and restores the data. A down that re-creates a dropped column restores only its shape, so it doesn't count.
- **roll-forward-only**: irreversible by nature, so recovery is another migration and the deploy gate should know.
- **backup-gated**: a destructive step that needs a named backup or snapshot first.

A down you didn't read is reported as "not read".

### 7. Report

Rank findings as **blocker** (data loss without a plan, a traffic-blocking lock on a hot table, or a rollout or rollback contradiction), **should-fix** or **note**. Lead with the migration that must not run as it stands. Then ask per finding whether to draft the fix.

## Output format

```
# Migration safety review — <migration file(s)>

**Engine:** <engine, and where it was read from> · **Deploy order:** <migrate-then-deploy / same release / unknown>

**Assumptions** (verified = observed this session, inferred = follows from something observed, assumed = neither)
- <premise> — <tag> — <which findings change if wrong>

## Blockers (<N>)
### B1. <short title> — `path/to/migration:<line>`
**Evidence:** <quoted DDL>
**Failure:** <deploy does X → traffic sees Y>
**Safe alternative:** <one line>

## Should-fix (<N>)
### S1. <same shape as B1>

## Notes (<N>)
- `path:line` — <one-liner>

## Rollback (per migration)
- `<migration>` — reversible / roll-forward-only / backup-gated / not read — <evidence from reading the down>
```

A clean migration gets the short form:

```
# Migration safety review — 20260707_add_preferences — no findings
Nullable add is metadata-only; index is CONCURRENTLY (runner runs it outside a transaction — verified in <runner config>); old code unreferenced (searched: `preferences`, `Preferences` — zero hits); rollback: reversible, down drops an empty column.
```
