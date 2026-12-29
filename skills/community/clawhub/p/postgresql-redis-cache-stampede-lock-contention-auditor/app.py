#!/usr/bin/env python3
"""
PostgreSQL & Redis Cache-Stampede & Lock-Contention Auditor
Zero-dependency, 100% offline cache concurrency auditor and thundering-herd simulator.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


PENALTIES = {
    "CRITICAL": 30,
    "HIGH": 18,
    "MEDIUM": 10,
}


@dataclass
class CacheFinding:
    rule_id: str
    severity: str
    title: str
    evidence: str
    remediation: str


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to access symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def audit_cache_config(cfg: Dict[str, Any]) -> Dict[str, Any]:
    findings: List[CacheFinding] = []

    redis_cfg = cfg.get("redis", {}) or {}
    pg_cfg = cfg.get("postgres", {}) or {}

    # CACHE-001: Singleflight / distributed mutex coalescing
    singleflight = bool(redis_cfg.get("singleflight_enabled", False))
    lock_strat = str(redis_cfg.get("lock_strategy", "none")).lower()
    if not singleflight and lock_strat in {"", "none"}:
        findings.append(
            CacheFinding(
                rule_id="CACHE-001",
                severity="CRITICAL",
                title="Missing singleflight coalescing or distributed mutex lock on cache misses",
                evidence=f"singleflight_enabled={singleflight}, lock_strategy='{lock_strat}'",
                remediation="Enable in-process singleflight request coalescing or Redis SET NX PX mutex locks for hot keys.",
            )
        )

    # CACHE-002: TTL Jitter >= 10%
    jitter_pct = float(redis_cfg.get("ttl_jitter_pct", 0))
    if jitter_pct < 10.0:
        findings.append(
            CacheFinding(
                rule_id="CACHE-002",
                severity="HIGH",
                title=f"Insufficient TTL jitter ({jitter_pct}% < 10%) risks synchronized expiry storms",
                evidence=f"ttl_jitter_pct={jitter_pct}",
                remediation="Add 10%-25% randomized TTL jitter to spread cache refresh load evenly over time.",
            )
        )

    # CACHE-003: Bounded TTL & safe Redis eviction policy
    default_ttl = int(redis_cfg.get("default_ttl_sec", 0))
    eviction = str(redis_cfg.get("maxmemory_policy", "noeviction")).lower()
    if default_ttl <= 0 or eviction == "noeviction":
        findings.append(
            CacheFinding(
                rule_id="CACHE-003",
                severity="HIGH",
                title="Unbounded cache TTL or unsafe Redis `noeviction` policy",
                evidence=f"default_ttl_sec={default_ttl}, maxmemory_policy='{eviction}'",
                remediation="Set positive default_ttl_sec and use `allkeys-lru` or `allkeys-lfu` for cache workloads.",
            )
        )

    # CACHE-004: PostgreSQL lock_timeout and statement_timeout
    lock_t = int(pg_cfg.get("lock_timeout_ms", 0))
    stmt_t = int(pg_cfg.get("statement_timeout_ms", 0))
    if lock_t <= 0 or lock_t > 5000 or stmt_t <= 0 or stmt_t > 15000:
        findings.append(
            CacheFinding(
                rule_id="CACHE-004",
                severity="CRITICAL",
                title="Missing or excessive PostgreSQL lock_timeout / statement_timeout",
                evidence=f"lock_timeout_ms={lock_t}, statement_timeout_ms={stmt_t}",
                remediation="Set PostgreSQL lock_timeout <= 5000ms and statement_timeout <= 15000ms to prevent lock-queue cascades.",
            )
        )

    # CACHE-005: Stale-while-revalidate & negative caching
    swr = bool(redis_cfg.get("stale_while_revalidate", False))
    neg_cache = bool(redis_cfg.get("cache_null_results", False))
    if not swr or not neg_cache:
        findings.append(
            CacheFinding(
                rule_id="CACHE-005",
                severity="HIGH",
                title="Missing stale-while-revalidate or negative-caching guard",
                evidence=f"stale_while_revalidate={swr}, cache_null_results={neg_cache}",
                remediation="Enable stale-while-revalidate for hot reads and short-TTL negative caching (30s-60s) to block cache penetration.",
            )
        )

    # CACHE-006: PostgreSQL connection pool cap
    pool_max = int(pg_cfg.get("pool_max_connections", 0))
    pgbouncer = bool(pg_cfg.get("pgbouncer_enabled", False))
    if pool_max <= 0 or (pool_max > 200 and not pgbouncer):
        findings.append(
            CacheFinding(
                rule_id="CACHE-006",
                severity="MEDIUM",
                title="Missing or oversized PostgreSQL connection pool without PgBouncer",
                evidence=f"pool_max_connections={pool_max}, pgbouncer_enabled={pgbouncer}",
                remediation="Cap direct PostgreSQL pool <= 200 connections or front with PgBouncer in transaction pooling mode.",
            )
        )

    score = 100
    crit_count = 0
    for f in findings:
        score -= PENALTIES.get(f.severity, 10)
        if f.severity == "CRITICAL":
            crit_count += 1
    score = max(0, min(100, score))

    if score >= 85 and crit_count == 0:
        verdict = "STAMPEDE_SAFE"
    elif score >= 60 and crit_count == 0:
        verdict = "CONTENTION_WARNING"
    else:
        verdict = "THUNDERING_HERD_RISK"

    return {
        "service_name": cfg.get("service_name", "unnamed-service"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "concurrency_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "findings": [asdict(f) for f in findings],
    }


def simulate_stampede(
    cfg: Dict[str, Any],
    concurrent_requests: int = 1000,
    db_query_ms: float = 45.0,
) -> Dict[str, Any]:
    redis_cfg = cfg.get("redis", {}) or {}
    pg_cfg = cfg.get("postgres", {}) or {}
    pool_max = max(1, int(pg_cfg.get("pool_max_connections", 50)))

    singleflight = bool(redis_cfg.get("singleflight_enabled", False))
    lock_strat = str(redis_cfg.get("lock_strategy", "none")).lower()
    swr = bool(redis_cfg.get("stale_while_revalidate", False))

    db_queries_unguarded = concurrent_requests
    if singleflight or lock_strat not in {"", "none"}:
        db_queries_guarded = 1
    else:
        db_queries_guarded = concurrent_requests

    reduction_pct = round(((db_queries_unguarded - db_queries_guarded) / db_queries_unguarded) * 100.0, 2) if db_queries_unguarded else 0.0

    # Queueing latency approximation under pool saturation
    unguarded_waves = (db_queries_unguarded + pool_max - 1) // pool_max
    p99_unguarded_ms = round(unguarded_waves * db_query_ms, 2)
    p99_guarded_ms = 2.5 if swr and db_queries_guarded == 1 else round(db_query_ms + 3.0, 2)

    return {
        "concurrent_hot_key_misses": concurrent_requests,
        "pg_pool_max_connections": pool_max,
        "singleflight_or_mutex_active": db_queries_guarded == 1,
        "stale_while_revalidate_active": swr,
        "db_queries_without_guard": db_queries_unguarded,
        "db_queries_with_guard": db_queries_guarded,
        "db_load_reduction_pct": reduction_pct,
        "estimated_p99_ms_without_guard": p99_unguarded_ms,
        "estimated_p99_ms_with_guard": p99_guarded_ms,
    }


def render_markdown(audit_rep: Dict[str, Any], sim_rep: Optional[Dict[str, Any]] = None) -> str:
    s = audit_rep["summary"]
    lines = [
        f"# PostgreSQL & Redis Cache-Stampede Audit: `{audit_rep['service_name']}`",
        "",
        f"- **Concurrency Resilience Score:** **{s['concurrency_score']} / 100** (`{s['verdict']}`)",
        f"- **Total Findings:** {s['total_findings']} (`{s['critical_findings']}` Critical)",
        "",
        "## Audit Findings",
        "",
        "| Rule | Severity | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- |",
    ]
    if not audit_rep["findings"]:
        lines.append("| — | — | All cache & PG lock guards active | Clean config | Ready for high-concurrency traffic spikes. |")
    else:
        for f in audit_rep["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | {f['title']} | `{f['evidence']}` | {f['remediation']} |")

    if sim_rep:
        lines.extend([
            "",
            "## Hot-Key Stampede Simulation",
            "",
            f"- **Concurrent Misses:** `{sim_rep['concurrent_hot_key_misses']:,}`",
            f"- **DB Queries (Unguarded -> Guarded):** `{sim_rep['db_queries_without_guard']:,}` -> **`{sim_rep['db_queries_with_guard']}`** (`{sim_rep['db_load_reduction_pct']}%` reduction)",
            f"- **Estimated P99 Latency:** `{sim_rep['estimated_p99_ms_without_guard']}ms` -> **`{sim_rep['estimated_p99_ms_with_guard']}ms`**",
        ])

    return "\n".join(lines) + "\n"


def build_hardened_config() -> Dict[str, Any]:
    return {
        "service_name": "catalog-read-api",
        "redis": {
            "singleflight_enabled": True,
            "lock_strategy": "redis_set_nx_px",
            "default_ttl_sec": 300,
            "ttl_jitter_pct": 20,
            "maxmemory_policy": "allkeys-lfu",
            "stale_while_revalidate": True,
            "cache_null_results": True,
        },
        "postgres": {
            "lock_timeout_ms": 2000,
            "statement_timeout_ms": 8000,
            "pool_max_connections": 100,
            "pgbouncer_enabled": True,
        },
    }


def run_self_test() -> int:
    print("[-] Running PostgreSQL & Redis Cache-Stampede Auditor Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Hardened Config -> STAMPEDE_SAFE (100/100)
        good_cfg = build_hardened_config()
        c_file = tmp_dir / "cache_config.json"
        c_file.write_text(json.dumps(good_cfg, indent=2), encoding="utf-8")
        good_rep = audit_cache_config(good_cfg)
        assert good_rep["summary"]["verdict"] == "STAMPEDE_SAFE" and good_rep["summary"]["concurrency_score"] == 100
        print("  [1] Hardened Redis+PG Config    : PASS (Score: 100, Verdict: STAMPEDE_SAFE)")

        # Test 2: Fragile Config -> THUNDERING_HERD_RISK triggering CACHE-001..CACHE-006
        bad_cfg = {
            "service_name": "unprotected-api",
            "redis": {
                "singleflight_enabled": False,
                "lock_strategy": "none",
                "default_ttl_sec": 0,
                "ttl_jitter_pct": 0,
                "maxmemory_policy": "noeviction",
                "stale_while_revalidate": False,
                "cache_null_results": False,
            },
            "postgres": {
                "lock_timeout_ms": 0,
                "statement_timeout_ms": 0,
                "pool_max_connections": 500,
                "pgbouncer_enabled": False,
            },
        }
        bad_rep = audit_cache_config(bad_cfg)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "THUNDERING_HERD_RISK"
        assert {"CACHE-001", "CACHE-002", "CACHE-003", "CACHE-004", "CACHE-005", "CACHE-006"}.issubset(rules)
        print(f"  [2] Thundering-Herd Risk Gate   : PASS (Score: {bad_rep['summary']['concurrency_score']}, Rules: {sorted(rules)})")

        # Test 3: 1,000-Request Hot-Key Stampede Simulation -> 99.9% DB Load Reduction
        sim = simulate_stampede(good_cfg, concurrent_requests=1000, db_query_ms=45.0)
        assert sim["db_queries_with_guard"] == 1 and sim["db_load_reduction_pct"] == 99.9
        print(f"  [3] 1,000-Req Stampede Sim      : PASS (1000 -> 1 DB query, {sim['db_load_reduction_pct']}% reduction)")

        # Test 4: Markdown Audit Report Rendering
        md = render_markdown(good_rep, sim)
        assert "Hot-Key Stampede Simulation" in md and "99.9%" in md
        print(f"  [4] Markdown Audit Report       : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(c_file).name == "cache_config.json"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pg-redis-stampede-auditor",
        description="Zero-dependency offline PostgreSQL & Redis Cache-Stampede & Lock-Contention Auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-config", help="Scaffold a hardened cache_config.json")
    p_init.add_argument("--out", required=True, help="Output JSON file path")

    p_aud = sub.add_parser("audit-config", help="Audit Redis & PostgreSQL cache/lock configuration")
    p_aud.add_argument("--config", required=True, help="Path to cache_config.json")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    p_sim = sub.add_parser("simulate-stampede", help="Simulate a concurrent hot-key cache stampede")
    p_sim.add_argument("--config", required=True, help="Path to cache_config.json")
    p_sim.add_argument("--concurrent", type=int, default=1000, help="Concurrent requests hitting expired key")
    p_sim.add_argument("--db-query-ms", type=float, default=45.0, help="Baseline PostgreSQL query latency in ms")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-config":
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(build_hardened_config(), indent=2), encoding="utf-8")
        print(f"[+] Created hardened cache config: {out_p}")
        return 0

    if args.command == "audit-config":
        cfg = json.loads(_ensure_safe_file(pathlib.Path(args.config)).read_text(encoding="utf-8"))
        rep = audit_cache_config(cfg)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "THUNDERING_HERD_RISK" else 1

    if args.command == "simulate-stampede":
        cfg = json.loads(_ensure_safe_file(pathlib.Path(args.config)).read_text(encoding="utf-8"))
        sim = simulate_stampede(cfg, args.concurrent, args.db_query_ms)
        print(json.dumps(sim, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
