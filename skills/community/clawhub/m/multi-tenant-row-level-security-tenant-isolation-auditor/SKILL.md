---
name: multi-tenant-row-level-security-tenant-isolation-auditor
description: Zero-dependency offline B2B SaaS multi-tenant Row-Level Security (RLS) and tenant-isolation auditor for PostgreSQL schemas, SQL queries, and cache/storage configs. Audits against 6 deterministic isolation rules (TENANT-001 to TENANT-006) catching missing tenant_id columns, missing ENABLE/FORCE ROW LEVEL SECURITY, missing RLS policies, unscoped SQL queries, unprefixed cache keys, and BYPASSRLS app roles, generating Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Multi-Tenant Row-Level Security & Tenant-Isolation Auditor

A production-grade, 100% offline, zero-dependency B2B SaaS multi-tenancy security auditor for backend engineers, DBAs, and enterprise security reviewers. Scans PostgreSQL schema DDL (`.sql`), application query files (`.sql`), and tenancy configs locally to catch cross-tenant data leakage bugs before they reach production or enterprise SOC2/pen-test audits.

## When to Use This Skill

- Before launching a multi-tenant B2B SaaS application on PostgreSQL, Supabase, or Neon.
- During pull-request reviews on new database tables, migrations, or raw SQL queries to verify every tenant table has `ENABLE` + `FORCE ROW LEVEL SECURITY` and every query filters by `tenant_id`.
- To verify Redis cache key prefixes, S3 storage key prefixes, and non-`BYPASSRLS` database application roles.

## Multi-Tenant Isolation Rule Matrix (TENANT-001 to TENANT-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `TENANT-001` | Missing `tenant_id` Column on Tenant Table | Critical | `CREATE TABLE` definition lacks a `tenant_id` / `org_id` / `organization_id` discriminator column. |
| `TENANT-002` | Missing PostgreSQL RLS Enablement | Critical | Tenant table lacks `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` or `FORCE ROW LEVEL SECURITY`. |
| `TENANT-003` | Missing Tenant Isolation RLS Policy | Critical | Tenant table lacks a `CREATE POLICY` referencing `current_setting('app.current_tenant_id')` or `tenant_id`. |
| `TENANT-004` | Unscoped SQL Query (Cross-Tenant Leak) | Critical | Application `SELECT`, `UPDATE`, or `DELETE` query omits `tenant_id` / `org_id` in its `WHERE` clause. |
| `TENANT-005` | Unprefixed Shared Cache / Storage Keys | High | Redis cache key templates or object-storage paths lack `{tenant_id}` / `{org_id}` namespace isolation. |
| `TENANT-006` | Over-Privileged `SUPERUSER` / `BYPASSRLS` Role | High | Application DB role has `SUPERUSER` or `BYPASSRLS`, silently disabling all PostgreSQL RLS policies. |

## CLI Usage

### 1. Scaffold a Hardened B2B SaaS Multi-Tenant Demo
```bash
python3 app.py init-demo --out ./rls_audit
```

### 2. Audit PostgreSQL Schema, Queries & Tenancy Config (0-100 Score)
```bash
python3 app.py audit \
  --schema ./rls_audit/schema.sql \
  --queries ./rls_audit/queries.sql \
  --config ./rls_audit/tenancy_config.json \
  --out ./rls_audit/report.json \
  --md ./rls_audit/report.md
```

### 3. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Read-Only Static Analysis:** Never connects to live PostgreSQL/Redis instances and never reads `.env`, passwords, or symlinks.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
