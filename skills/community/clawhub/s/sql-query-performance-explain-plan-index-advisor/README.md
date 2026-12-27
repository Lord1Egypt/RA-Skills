# SQL Query Performance, EXPLAIN Plan & Index Advisor

A zero-dependency, 100% offline SQL query performance optimizer, `EXPLAIN` plan analyzer, and composite index advisor for PostgreSQL, MySQL, and SQLite. Detect `SELECT *`, leading-wildcard `LIKE`, non-SARGable `WHERE` clauses, unbounded `ORDER BY`, deep `OFFSET` pagination, and full table scans (`Seq Scan`)—then emit zero-downtime `CREATE INDEX CONCURRENTLY` DDL.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Run live in-memory SQLite EXPLAIN QUERY PLAN before/after index proof
python3 app.py benchmark-sqlite

# 3. Audit a SQL query + optional EXPLAIN plan dump
python3 app.py audit-sql --sql ./slow_query.sql --explain ./explain.txt --md ./perf_report.md
```
