---
name: sql-explainer-optimizer
description: "SQL assistant for agents: builds a safe SELECT from a schema (DDL, table list) and a natural-language question, then runs it locally in a temporary SQLite database (CREATE TABLE/INDEX/VIEW only, temporary file is deleted). Keywords: sql, query, select, schema, sqlite."
license: MIT
---

# SQL Assistant

Builds SQL from a database schema and a question. Runs locally, no API keys.

## When to use

- A DDL/schema and a question are available: "how many paid orders per city".
- You must prove that a query against an unknown database changes nothing.
- An agent is about to run `UPDATE`/`DELETE`/`DROP` on a foreign table — build a read-only SELECT first.

## How to use

```bash
python3 scripts/sql_assistant.py --schema schema.sql --question "How many paid orders per city?" --execute
python3 scripts/sql_assistant.py --demo
```

| Flag | Meaning |
|---|---|
| `--schema <file>` | DDL, table list or CSV |
| `--question "<text>"` | natural-language question |
| `--dialect sqlite\|postgres` | SQL dialect |
| `--format sql\|explain\|json` | output format |
| `--execute` | run the SELECT on a temporary SQLite database |

## Rules

- Read-only: only `SELECT` is generated, mutations are rejected.
- Executable DDL is restricted: only `CREATE TABLE`, `CREATE INDEX` and `CREATE VIEW` from the given schema are executed; any other DDL is rejected with exit code 2.
- An ambiguous question returns `needs_clarification` instead of a guess.
- No network access; execution happens on a temporary local database that is deleted right after the run.

## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only a temporary SQLite database in the system temp directory — it is created for the run and deleted immediately afterwards; no foreign files are created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** only the skill's own temporary folder is removed;
- **External programs:** none — only its own Python code (standard library) runs.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.
