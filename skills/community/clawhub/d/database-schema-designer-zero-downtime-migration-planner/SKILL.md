---
name: database-schema-designer-zero-downtime-migration-planner
description: Enterprise-grade, 100% offline SQL migration static analyzer, zero-downtime architecture planner, expand-contract UP/DOWN script generator, and Mermaid ER diagram exporter powered by Python 3.10+ standard library.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
tags:
  - database
  - postgresql
  - sqlite
  - sql-migrations
  - zero-downtime
  - schema-design
  - er-diagram
author: Mohammad Nazir / Vexora AI
---

# Database Schema Designer & Zero-Downtime Migration Planner

## 1. Overview
The **Database Schema Designer & Zero-Downtime Migration Planner** is a zero-cost (`$0.00`), **100% offline** SQL static analyzer and zero-downtime migration toolkit using only Python 3.10+ standard library modules (`re`, `json`, `argparse`, `tempfile`, `sqlite3`). It audits migration files for table-locking DDL hazards, enforces the 3-Phase Expand-Contract Protocol, scaffolds paired `UP`/`DOWN` migrations, and exports Mermaid `erDiagram` charts — without ever connecting to live production databases.

---

## 2. 3-Phase Expand-Contract Zero-Downtime Protocol
1. **Phase 1 — Expand (Additive Only):** Add nullable columns, `CREATE INDEX CONCURRENTLY`, or `NOT VALID` constraints while keeping running app versions 100% compatible.
2. **Phase 2 — Migrate (Dual-Write & Backfill):** Deploy dual-write application code, backfill historical rows in throttled batches, and verify row parity.
3. **Phase 3 — Contract (Cleanup):** After zero reads/writes depend on legacy columns/tables, drop deprecated assets and enforce deferred `NOT NULL` constraints.

---

## 3. Dangerous Locking DDL Hazard Matrix

| Rule ID | Severity | Anti-Pattern | Risk | Zero-Downtime Fix |
| :--- | :--- | :--- | :--- | :--- |
| **DDL-001** | `HIGH` | `CREATE INDEX` without `CONCURRENTLY` (PostgreSQL) | Exclusive write lock blocking INSERT/UPDATE/DELETE | Use `CREATE INDEX CONCURRENTLY IF NOT EXISTS`. |
| **DDL-002** | `HIGH` | `ADD COLUMN ... NOT NULL` without `DEFAULT` | Table rewrite / lock on large tables | Add nullable column first, backfill, then validate `NOT NULL`. |
| **DDL-003** | `CRITICAL` | `DROP TABLE` / `TRUNCATE` / `DROP COLUMN` | Breaks live queries immediately | Use 3-Phase Expand-Contract before dropping. |
| **DDL-004** | `MEDIUM` | `ALTER COLUMN ... TYPE` | Full table rewrite lock | Add new typed column, dual-write, backfill, then swap. |
| **DDL-005** | `LOW` | Missing `IF NOT EXISTS` / `IF EXISTS` | Non-idempotent retry/rollback failure | Guard `CREATE`/`DROP` with `IF [NOT] EXISTS`. |

---

## 4. Exact CLI Execution Commands (`app.py`, Python 3.10+ Stdlib Only)
1. **Audit a SQL migration file (`0–100` Safety Score + Verdict):**
   `python app.py audit-sql ./migration.sql --dialect postgres --json --strict`
2. **Generate paired Expand-Contract `UP` and `DOWN` SQL scripts:**
   `python app.py generate-migration --name add_user_email --table users --action add-column --column email --col-type "VARCHAR(255)" --output-dir ./migrations`
3. **Export a Mermaid `erDiagram` from a SQL schema file:**
   `python app.py generate-er ./schema.sql --output er_diagram.mmd`
4. **Run the built-in 5-case isolated self-test suite (including SQLite DDL dry-run):**
   `python app.py self-test`

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read`, `Write`, `Bash(python3 *)`
- **Network Access:** None (`100%` offline static SQL analysis; never connects to production databases or reads `.env`/connection strings).
- **Isolated Self-Tests:** All 5 self-tests run strictly inside `tempfile.TemporaryDirectory()` using an ephemeral in-memory/temp SQLite database.
