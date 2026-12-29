# PostgreSQL & Redis Cache-Stampede & Lock-Contention Auditor

A zero-dependency, 100% offline caching and concurrency auditor for Redis + PostgreSQL architectures. Validate singleflight coalescing, TTL jitter, Redis eviction policy, PostgreSQL `lock_timeout`/`statement_timeout`, negative caching, and PgBouncer pool caps (`CACHE-001` to `CACHE-006`)—then simulate a 1,000-request hot-key stampede locally.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a hardened Redis + PostgreSQL config
python3 app.py init-config --out ./cache_audit/cache_config.json

# 3. Audit configuration & simulate hot-key stampede
python3 app.py audit-config --config ./cache_audit/cache_config.json --md ./cache_audit/report.md
python3 app.py simulate-stampede --config ./cache_audit/cache_config.json --concurrent 1000 --db-query-ms 45
```
