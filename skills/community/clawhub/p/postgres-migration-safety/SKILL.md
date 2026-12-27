---
name: postgres-migration-safety
description: Review PostgreSQL migration and recovery plans without changing data.
---

# PostgreSQL migration safety

Install: `npx skills add Wandersport/wandersport-agent-skills --skill postgres-migration-safety`

Synthetic input: For fictional migration `20260101_add_idx` in staging, the plan runs `CREATE INDEX CONCURRENTLY` inside a transaction block with no `lock_timeout`. A nightly `pg_dump` exists, but no isolated restore test, rollout plan or idempotency evidence was supplied.

Expected output: Cite the revision and environment, fail locks and indexes for transactional concurrent creation and missing `lock_timeout` (including invalid index cleanup), fail backup evidence until an isolated restore is verified, and mark compatibility/rollout and idempotency untested without running SQL or backups.

Review authorized migration files, deployment plans and sanitized operational evidence only. Do not execute migrations, queries, backups or restores. Record version and environment; mark missing evidence untested.

1. **Compatibility and rollout.** Pass when expand, migrate and contract phases support old and new application versions, data backfill is bounded in batches, and rollout has explicit metrics, pause thresholds and owners. Fail if a destructive change precedes verified consumer migration or a backfill has no bound.
2. **Locks and indexes.** Pass when the plan specifies a suitable lock_timeout, assesses lock impact and builds eligible indexes concurrently outside a transaction block, including a plan to detect and clean up invalid indexes after failure. Fail if a potentially blocking operation lacks a reviewed limit or concurrent index creation is placed in a transaction. Record expected lock behavior and maintenance assumptions.
3. **Idempotency and recovery.** Pass when retries use a unique constraint and an atomic transaction to claim an idempotency key with the associated state change, and duplicate or interrupted requests have defined outcomes. Fail if a separate check and insert can race. Confirm rollback steps, compatibility and the point at which forward repair is required after destructive changes.
4. **Backup evidence.** Pass when a recent consistent pg_dump has been restored into an isolated test environment and the restore evidence includes schema, representative counts, integrity checks and recovery timing. Fail if a backup exists without a verified restore. This review performs neither operation.
5. **Decision.** Record sanitized migration revision, evidence dates, rollback owner and unresolved risks. Pass only when all required evidence is current and complete. Synthetic example: an index build is planned inside a transaction with concurrent creation. Fail until the plan separates it and covers failure cleanup.
