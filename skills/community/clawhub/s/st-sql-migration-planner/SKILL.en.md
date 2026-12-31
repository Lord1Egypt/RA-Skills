---
name: sql-migration-planner
description: "Builds a schema migration plan: up/down steps, backward compatibility and lock estimates. Deterministic offline parsing, it does not invent facts and executes nothing. Keywords: locale, i18n, audit."
license: MIT
---

# Schema migration plan (sql-migration-planner)

## When to use

- a migration plan is needed before a release
- a schema change breaks old code and compatibility must be checked
- you need to estimate how long the table stays locked
- you need the rollback: what can be reverted and what cannot

## How to use

```bash
python3 scripts/sql_migrate.py --spec migration.md
```

```bash
python3 scripts/sql_migrate.py --spec migration.md --json
```

```bash
python3 scripts/sql_migrate.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| parses a change description into a list of operations | implemented |
| gives an up step and a down step for every operation | implemented |
| checks backward compatibility between steps | implemented |
| estimates the lock time by operation type | implemented |
| marks irreversible steps that need a backup | implemented |
| produces a plan with a maintenance window flag | implemented |


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** none — the skill writes nothing to disk;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | success |
| 1 | bad input or missing file |
| 2 | problems found |

## When NOT to use

- the migration must be executed on a database
- you work with the schema of a live database
- you need vendor-specific SQL for a specific engine

## Limits

- does not connect to a database and executes nothing
- lock estimates are generic for PostgreSQL-like engines
- does not test the plan against real data and table sizes

Portfolio block: data — Data & analytics.
