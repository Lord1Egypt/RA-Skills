---
name: sqlshield-migration-auditor
description: Zero-downtime SQL, PostgreSQL, Supabase, and ORM schema migration auditor — catches table-locking ALTER statements, destructive DROPs, unbounded DELETE/UPDATEs, missing FK indexes, and SELECT * queries offline.
---

# SQLShield — Zero-Downtime SQL & Schema Migration Auditor

Prevent production database outages before running migrations. **SQLShield** scans `.sql`, Prisma, and SQLAlchemy/ORM files locally to catch destructive statements, write-blocking table locks, and missing foreign-key indexes.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Audit PostgreSQL, Supabase, MySQL, or SQLAlchemy/Prisma migrations before deploying to production.
- Catch table-locking `ADD COLUMN ... NOT NULL` or non-concurrent `CREATE INDEX` statements.
- Generate a **zero-downtime expand-and-contract migration plan** with rollback SQL.

---

## Step 1: Run the Deterministic SQL Auditor

```bash
python scripts/sql_auditor.py --path .
```

Review `db_safety_score (0–100)`, `verdict` (`SAFE_TO_MIGRATE` / `REVIEW_LOCKS` / `BLOCK_MIGRATION`), and every `file:line` finding.

---

## Step 2: Convert Risky Migrations to Zero-Downtime Steps

1. **`SQL-001` / `SQL-002` (`CRITICAL`):** Never execute destructive `DROP` or unbounded `DELETE`/`UPDATE` directly. Split into: (a) stop code references, (b) snapshot/backup, (c) drop in a follow-up migration.
2. **`SQL-003` / `SQL-004` (`HIGH`):** Rewrite `CREATE INDEX` as `CREATE INDEX CONCURRENTLY`, and add columns nullable or with safe defaults before enforcing `NOT NULL`.
3. **`SQL-005` / `SQL-006` (`MEDIUM`):** Add `index=True` on foreign keys and replace `SELECT *` with explicit column lists.

---

## Step 3: Deliver Safe Up + Down Migration & Re-Verify

Always provide both **Forward (Up) SQL** and **Rollback (Down) SQL**, then re-run `python scripts/sql_auditor.py --path .` to confirm `SAFE_TO_MIGRATE`.
