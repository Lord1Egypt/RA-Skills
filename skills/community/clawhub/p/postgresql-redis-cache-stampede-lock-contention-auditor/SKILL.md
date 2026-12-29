---
name: postgresql-redis-cache-stampede-lock-contention-auditor
description: Zero-dependency offline PostgreSQL and Redis cache-stampede, thundering-herd, and lock-contention auditor and simulator. Validates cache and database concurrency configs against 6 SRE rules (CACHE-001 to CACHE-006) covering singleflight request coalescing, TTL jitter, Redis eviction policy, PostgreSQL lock_timeout and statement_timeout, negative caching, and PgBouncer pool caps, and simulates hot-key expiry storms with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# PostgreSQL & Redis Cache-Stampede & Lock-Contention Auditor

A production-grade, 100% offline, zero-dependency caching and database concurrency auditor for backend engineers, DBAs, and SREs. Audits Redis and PostgreSQL concurrency configurations against 6 deterministic reliability rules (`CACHE-001` to `CACHE-006`) and simulates 1,000+ concurrent requests hitting an expired hot key to quantify how singleflight coalescing and stale-while-revalidate prevent database meltdowns.

## When to Use This Skill

- Before launching high-read endpoints backed by Redis + PostgreSQL (pricing pages, session lookups, product catalogs, feature flags).
- After experiencing Redis eviction storms, cache-penetration spikes, or PostgreSQL `LockManager` / `idle in transaction` pileups.
- As a deterministic CI/CD architecture gate enforcing `lock_timeout`, TTL jitter, and singleflight request coalescing.

## Cache & Lock-Contention Rule Matrix (CACHE-001 to CACHE-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `CACHE-001` | Missing Singleflight / Mutex Coalescing | Critical | Neither `singleflight_enabled` nor a distributed mutex lock is active for hot-key cache misses. |
| `CACHE-002` | Missing TTL Jitter (`< 10%`) | High | Fixed synchronized TTLs cause mass-expiry waves that slam PostgreSQL simultaneously. |
| `CACHE-003` | Unbounded Keys or `noeviction` Policy | High | Missing `default_ttl_sec` or Redis `maxmemory_policy: noeviction` on a cache instance (causes OOM write failures). |
| `CACHE-004` | Missing PostgreSQL Lock/Statement Timeouts | Critical | Missing `pg_lock_timeout_ms` (`<= 5000ms`) or `pg_statement_timeout_ms` (`<= 15000ms`), risking lock-queue cascades. |
| `CACHE-005` | Cache-Penetration & Stale Fallback Exposure | High | Missing `stale_while_revalidate` or negative-caching (`cache_null_results`) for non-existent key floods. |
| `CACHE-006` | Unbounded DB Connection Pool | Medium | `pg_pool_max` missing or `> 200` without PgBouncer transaction pooling. |

## CLI Usage

### 1. Scaffold a Hardened Redis + PostgreSQL Config
```bash
python3 app.py init-config --out ./cache_audit/cache_config.json
```

### 2. Audit Cache & Lock Configuration (0-100 Score)
```bash
python3 app.py audit-config \
  --config ./cache_audit/cache_config.json \
  --out ./cache_audit/report.json \
  --md ./cache_audit/report.md
```

### 3. Simulate a 1,000-Request Hot-Key Cache Stampede
```bash
python3 app.py simulate-stampede --config ./cache_audit/cache_config.json --concurrent 1000 --db-query-ms 45
```

### 4. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Zero Live DB/Redis Connections:** Never connects to production Redis or PostgreSQL instances and never reads `.env` credentials.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
