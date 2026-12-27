#!/usr/bin/env python3
"""
SQL Query Performance, EXPLAIN Plan & Index Advisor
Zero-dependency, 100% offline SQL query & EXPLAIN analyzer with composite index advisor
and in-memory SQLite EXPLAIN QUERY PLAN benchmark verification.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sqlite3
import sys
import tempfile
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


PENALTIES = {
    "CRITICAL": 35,
    "HIGH": 20,
    "MEDIUM": 12,
}

NON_SARGABLE_RE = re.compile(
    r"\bWHERE\b[\s\S]{0,200}\b(?:LOWER|UPPER|TRIM|DATE|YEAR|MONTH|COALESCE|CAST|SUBSTR|SUBSTRING)\s*\(\s*([a-zA-Z_][a-zA-Z0-9_\.]*)\s*\)",
    re.IGNORECASE,
)
LEADING_WILDCARD_RE = re.compile(r"\bI?LIKE\s+'%[^']*'", re.IGNORECASE)
DEEP_OFFSET_RE = re.compile(r"\bOFFSET\s+(\d+)\b", re.IGNORECASE)
FULL_SCAN_RE = re.compile(r"\b(?:Seq\s+Scan|SCAN\s+TABLE|SCAN\s+[a-zA-Z_]|type:\s*ALL|FULL\s+TABLE\s+SCAN)\b", re.IGNORECASE)


@dataclass
class PerfFinding:
    rule_id: str
    severity: str
    title: str
    evidence: str
    recommendation: str


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to access symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def _recommend_indexes(sql_text: str) -> List[str]:
    recommendations: List[str] = []
    from_match = re.search(r"\bFROM\s+([a-zA-Z_][a-zA-Z0-9_]*)", sql_text, re.IGNORECASE)
    if not from_match:
        return recommendations
    table = from_match.group(1)

    eq_cols: List[str] = []
    range_cols: List[str] = []
    sort_cols: List[str] = []

    where_match = re.search(r"\bWHERE\b([\s\S]*?)(?:\bGROUP\s+BY\b|\bORDER\s+BY\b|\bLIMIT\b|;|$)", sql_text, re.IGNORECASE)
    if where_match:
        where_clause = where_match.group(1)
        for m in re.finditer(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*", where_clause):
            col = m.group(1)
            if col.upper() not in {"AND", "OR", "NOT"} and col not in eq_cols:
                eq_cols.append(col)
        for m in re.finditer(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\s*(?:>=|<=|>|<|\bBETWEEN\b)", where_clause, re.IGNORECASE):
            col = m.group(1)
            if col not in eq_cols and col not in range_cols:
                range_cols.append(col)

    order_match = re.search(r"\bORDER\s+BY\s+([a-zA-Z_][a-zA-Z0-9_]*)", sql_text, re.IGNORECASE)
    if order_match:
        col = order_match.group(1)
        if col not in eq_cols and col not in range_cols:
            sort_cols.append(col)

    # Equality -> Sort -> Range (ERS) composite index order
    ordered_cols = eq_cols + sort_cols + range_cols
    if ordered_cols:
        idx_name = f"idx_{table}_{'_'.join(ordered_cols[:4])}"
        col_list = ", ".join(ordered_cols[:4])
        recommendations.append(f"CREATE INDEX CONCURRENTLY IF NOT EXISTS {idx_name} ON {table} ({col_list});")
    return recommendations


def audit_sql_query(sql_text: str, explain_text: str = "") -> Dict[str, Any]:
    findings: List[PerfFinding] = []

    # PERF-001: SELECT *
    if re.search(r"\bSELECT\s+\*\s+FROM\b", sql_text, re.IGNORECASE):
        findings.append(
            PerfFinding(
                rule_id="PERF-001",
                severity="MEDIUM",
                title="Wildcard projection (SELECT *) detected",
                evidence="SELECT * FROM ...",
                recommendation="Project only required columns to reduce I/O and enable index-only covering scans.",
            )
        )

    # PERF-002: Leading wildcard LIKE
    m_like = LEADING_WILDCARD_RE.search(sql_text)
    if m_like:
        findings.append(
            PerfFinding(
                rule_id="PERF-002",
                severity="HIGH",
                title="Leading wildcard LIKE/ILIKE disables B-Tree index",
                evidence=m_like.group(0),
                recommendation="Use prefix matching ('term%'), pg_trgm GIN index, or FTS5/tsvector full-text search.",
            )
        )

    # PERF-003: Non-SARGable predicate
    m_sarg = NON_SARGABLE_RE.search(sql_text)
    if m_sarg:
        findings.append(
            PerfFinding(
                rule_id="PERF-003",
                severity="HIGH",
                title=f"Non-SARGable function wrapped around column '{m_sarg.group(1)}'",
                evidence=m_sarg.group(0).strip()[:90],
                recommendation=f"Rewrite predicate as a range comparison or create a functional expression index on {m_sarg.group(1)}.",
            )
        )

    # PERF-004: ORDER BY without LIMIT
    if re.search(r"\bORDER\s+BY\b", sql_text, re.IGNORECASE) and not re.search(r"\bLIMIT\b|\bFETCH\s+FIRST\b", sql_text, re.IGNORECASE):
        findings.append(
            PerfFinding(
                rule_id="PERF-004",
                severity="HIGH",
                title="Unbounded ORDER BY without LIMIT clause",
                evidence="ORDER BY present without LIMIT",
                recommendation="Add explicit LIMIT and align ORDER BY column with an index to avoid disk filesorts.",
            )
        )

    # PERF-005: Deep OFFSET pagination
    m_off = DEEP_OFFSET_RE.search(sql_text)
    if m_off and int(m_off.group(1)) >= 1000:
        findings.append(
            PerfFinding(
                rule_id="PERF-005",
                severity="MEDIUM",
                title=f"Deep OFFSET pagination ({m_off.group(1)}) causes linear scan overhead",
                evidence=m_off.group(0),
                recommendation="Switch to keyset/cursor pagination (`WHERE id > :last_seen_id ORDER BY id LIMIT N`).",
            )
        )

    # PERF-006: Full Table Scan in EXPLAIN output
    if explain_text and FULL_SCAN_RE.search(explain_text):
        m_scan = FULL_SCAN_RE.search(explain_text)
        findings.append(
            PerfFinding(
                rule_id="PERF-006",
                severity="CRITICAL",
                title="Full Table Scan detected in EXPLAIN plan",
                evidence=m_scan.group(0) if m_scan else "Seq Scan",
                recommendation="Add the recommended composite B-Tree index below and re-run EXPLAIN ANALYZE.",
            )
        )

    score = 100
    for f in findings:
        score -= PENALTIES.get(f.severity, 12)
    score = max(0, min(100, score))

    if score >= 85 and not any(f.severity == "CRITICAL" for f in findings):
        verdict = "OPTIMAL"
    elif score >= 60:
        verdict = "NEEDS_INDEXING"
    else:
        verdict = "SLOW_QUERY_RISK"

    recommended_indexes = _recommend_indexes(sql_text)

    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "efficiency_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "recommended_index_count": len(recommended_indexes),
        },
        "findings": [asdict(f) for f in findings],
        "recommended_indexes": recommended_indexes,
    }


def benchmark_sqlite_index() -> Dict[str, Any]:
    """Run an isolated in-memory SQLite EXPLAIN QUERY PLAN before/after index proof."""
    conn = sqlite3.connect(":memory:")
    cur = conn.cursor()
    cur.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, tenant_id INTEGER, status TEXT, created_at INTEGER, total_cents INTEGER)")
    rows = [(i, (i % 50) + 1, "paid" if i % 4 else "pending", 1700000000 + i * 60, (i % 900) * 100) for i in range(1, 5001)]
    cur.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", rows)
    conn.commit()

    query = "SELECT id, total_cents FROM orders WHERE tenant_id = 17 AND status = 'paid' ORDER BY created_at DESC LIMIT 20"

    plan_before = " | ".join(str(r[3]) for r in cur.execute(f"EXPLAIN QUERY PLAN {query}").fetchall())
    t0 = time.perf_counter()
    for _ in range(30):
        cur.execute(query).fetchall()
    ms_before = round((time.perf_counter() - t0) * 1000.0, 3)

    cur.execute("CREATE INDEX idx_orders_tenant_status_created ON orders (tenant_id, status, created_at DESC)")
    conn.commit()

    plan_after = " | ".join(str(r[3]) for r in cur.execute(f"EXPLAIN QUERY PLAN {query}").fetchall())
    t1 = time.perf_counter()
    for _ in range(30):
        cur.execute(query).fetchall()
    ms_after = round((time.perf_counter() - t1) * 1000.0, 3)
    conn.close()

    return {
        "rows_seeded": 5000,
        "plan_before": plan_before,
        "plan_after": plan_after,
        "elapsed_ms_before_30_runs": ms_before,
        "elapsed_ms_after_30_runs": ms_after,
        "index_used_after": "USING INDEX" in plan_after.upper(),
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        "# SQL Query Performance & Index Advisor Report",
        "",
        f"- **Query Efficiency Score:** **{s['efficiency_score']} / 100** (`{s['verdict']}`)",
        f"- **Total Findings:** {s['total_findings']}",
        "",
        "## Findings",
        "",
        "| Rule | Severity | Issue | Evidence | Recommendation |",
        "| :--- | :---: | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | No performance bottlenecks detected | Clean SQL | Query follows indexing and pagination best practices. |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | {f['title']} | `{f['evidence']}` | {f['recommendation']} |")

    if report["recommended_indexes"]:
        lines.extend(["", "## Recommended Zero-Downtime Indexes", "", "```sql"])
        lines.extend(report["recommended_indexes"])
        lines.append("```")

    return "\n".join(lines) + "\n"


def run_self_test() -> int:
    print("[-] Running SQL Query Performance & EXPLAIN Index Advisor Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Clean Keyset Indexed Query -> OPTIMAL (100/100)
        clean_sql = "SELECT id, total_cents FROM orders WHERE tenant_id = 42 AND id > 1000 ORDER BY id ASC LIMIT 25;"
        clean_rep = audit_sql_query(clean_sql, "Index Scan using idx_orders_tenant_id on orders")
        assert clean_rep["summary"]["verdict"] == "OPTIMAL" and clean_rep["summary"]["efficiency_score"] == 100
        print("  [1] Optimal Indexed Query       : PASS (Score: 100, Verdict: OPTIMAL)")

        # Test 2: Slow Anti-Pattern Query + Seq Scan EXPLAIN -> SLOW_QUERY_RISK
        slow_sql = "SELECT * FROM users WHERE LOWER(email) = 'a@b.com' AND bio LIKE '%founder%' ORDER BY created_at DESC OFFSET 5000;"
        slow_explain = "Seq Scan on users (cost=0.00..42100.00 rows=120000 width=256)"
        slow_rep = audit_sql_query(slow_sql, slow_explain)
        rules = {f["rule_id"] for f in slow_rep["findings"]}
        assert slow_rep["summary"]["verdict"] == "SLOW_QUERY_RISK"
        assert {"PERF-001", "PERF-002", "PERF-003", "PERF-004", "PERF-005", "PERF-006"}.issubset(rules)
        assert len(slow_rep["recommended_indexes"]) >= 1
        print(f"  [2] Slow SQL + Seq Scan Audit   : PASS (Score: {slow_rep['summary']['efficiency_score']}, Rules: {sorted(rules)})")

        # Test 3: Live In-Memory SQLite EXPLAIN QUERY PLAN Before/After Proof
        bench = benchmark_sqlite_index()
        assert "SCAN" in bench["plan_before"].upper()
        assert bench["index_used_after"] is True
        print(f"  [3] SQLite EXPLAIN Benchmark    : PASS (SCAN -> SEARCH USING INDEX, {bench['elapsed_ms_before_30_runs']}ms -> {bench['elapsed_ms_after_30_runs']}ms)")

        # Test 4: Audit Markdown Report & Recommended Index DDL
        md = render_markdown(slow_rep)
        assert "CREATE INDEX CONCURRENTLY" in md and "PERF-006" in md
        print(f"  [4] Markdown & Index DDL Render : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe File Path Verification
        sql_file = tmp_dir / "query.sql"
        sql_file.write_text(clean_sql, encoding="utf-8")
        assert _ensure_safe_file(sql_file).name == "query.sql"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sql-perf-index-advisor",
        description="Zero-dependency offline SQL Query Performance, EXPLAIN Plan & Index Advisor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_aud = sub.add_parser("audit-sql", help="Audit a SQL file and optional EXPLAIN plan output")
    p_aud.add_argument("--sql", required=True, help="Path to .sql file")
    p_aud.add_argument("--explain", help="Optional path to EXPLAIN plan text file")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    sub.add_parser("benchmark-sqlite", help="Run live in-memory SQLite EXPLAIN QUERY PLAN before/after index proof")
    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "benchmark-sqlite":
        print(json.dumps(benchmark_sqlite_index(), indent=2))
        return 0

    if args.command == "audit-sql":
        sql_text = _ensure_safe_file(pathlib.Path(args.sql)).read_text(encoding="utf-8")
        explain_text = _ensure_safe_file(pathlib.Path(args.explain)).read_text(encoding="utf-8") if args.explain else ""
        report = audit_sql_query(sql_text, explain_text)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(report), encoding="utf-8")
        print(json.dumps(report["summary"], indent=2))
        return 0 if report["summary"]["verdict"] != "SLOW_QUERY_RISK" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
