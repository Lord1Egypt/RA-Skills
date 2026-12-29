# Multi-Tenant Row-Level Security & Tenant-Isolation Auditor

A zero-dependency, 100% offline B2B SaaS multi-tenancy security auditor for PostgreSQL schemas, application SQL queries, and cache/storage configurations. Catch missing `tenant_id` columns, missing `ENABLE/FORCE ROW LEVEL SECURITY`, missing RLS policies, unscoped SQL queries, unprefixed cache keys, and `BYPASSRLS` app roles (`TENANT-001` to `TENANT-006`).

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold starter multi-tenant RLS demo
python3 app.py init-demo --out ./rls_audit

# 3. Audit schema, queries & config and export Markdown report
python3 app.py audit \
  --schema ./rls_audit/schema.sql \
  --queries ./rls_audit/queries.sql \
  --config ./rls_audit/tenancy_config.json \
  --md ./rls_audit/report.md
```
