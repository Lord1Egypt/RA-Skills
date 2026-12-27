---
name: sql-query-performance-explain-plan-index-advisor
description: Zero-dependency offline SQL query performance optimizer, EXPLAIN plan analyzer, and composite index advisor for PostgreSQL, MySQL, and SQLite. Audits SQL queries and EXPLAIN plans against 6 performance rules (PERF-001 to PERF-006), detects full table scans and non-SARGable predicates, emits zero-downtime CREATE INDEX CONCURRENTLY recommendations, and verifies index speedups with live in-memory SQLite EXPLAIN QUERY PLAN benchmarks.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# SQL Query Performance, EXPLAIN Plan & Index Advisor

A production-grade, 100% offline, zero-dependency SQL tuning and index-recommendation engine for backend engineers, DBAs, and AI coding agents. Analyzes slow SQL queries and `EXPLAIN` outputs locally, pinpoints full table scans and non-SARGable predicates, recommends exact composite B-Tree indexes (`CREATE INDEX CONCURRENTLY`), and verifies plan transitions (`SCAN` -> `SEARCH USING INDEX`) in an isolated in-memory SQLite sandbox.

## When to Use This Skill

- Before shipping new ORM/SQL queries on high-traffic tables to prevent full table scans and latency spikes.
- When diagnosing slow production queries from `pg_stat_statements`, MySQL slow query logs, or `EXPLAIN ANALYZE` dumps.
- To generate safe, zero-downtime composite index DDL following the Equality-before-Range-before-Sort (ERS) indexing rule.

## SQL Performance Rule Matrix (PERF-001 to PERF-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `PERF-001` | Wildcard Projection (`SELECT *`) | Medium | Fetches unnecessary columns, blocking index-only covering scans and inflating I/O. |
| `PERF-002` | Leading Wildcard `LIKE '%...'` | High | Disables standard B-Tree index lookups and forces full table scans; recommends trigram/FTS index. |
| `PERF-003` | Non-SARGable `WHERE` Predicate | High | Wraps indexed columns in functions (`LOWER(col)`, `YEAR(col)`, `DATE(col)`) preventing B-Tree index use. |
| `PERF-004` | Unbounded `ORDER BY` Without `LIMIT` | High | Sorts entire result sets in memory/disk without pagination bounds. |
| `PERF-005` | Deep `OFFSET` Pagination | Medium | Large `OFFSET` values scan and discard thousands of rows; recommends keyset/cursor pagination. |
| `PERF-006` | Full Table Scan in `EXPLAIN` Plan | Critical | Detects `Seq Scan`, `SCAN TABLE`, or `type: ALL` in supplied PostgreSQL/MySQL/SQLite `EXPLAIN` output. |

## CLI Usage

### 1. Audit a SQL File (with optional EXPLAIN Plan)
```bash
python3 app.py audit-sql \
  --sql ./queries/slow_orders.sql \
  --explain ./queries/explain.txt \
  --out ./perf_report.json \
  --md ./perf_report.md
```

### 2. Run Live In-Memory SQLite Index Verification Benchmark
```bash
python3 app.py benchmark-sqlite
```

### 3. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Zero Database Credentials:** Never connects to live production databases, never reads `.env` or connection strings, and runs benchmark verification exclusively in ephemeral in-memory SQLite (`:memory:`).
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
