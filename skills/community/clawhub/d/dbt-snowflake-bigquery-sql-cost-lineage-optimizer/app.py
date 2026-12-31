#!/usr/bin/env python3
"""
dbt, Snowflake & BigQuery SQL Cost & Lineage Optimizer
Zero-dependency, 100% offline Python 3.10+ Data Engineering & Warehouse FinOps engine
using exact Decimal math. Parses dbt ref()/source() DAG lineage, detects cycles and SQL
anti-patterns, audits 6 FinOps rules (DBT-001 to DBT-006), and outputs Markdown/JSON reports.
"""

from __future__ import annotations

import argparse
import dataclasses
import decimal
from decimal import Decimal, ROUND_HALF_UP
import json
import pathlib
import re
import sys
import tempfile
from typing import Any, Dict, List, Optional, Set, Tuple

decimal.getcontext().prec = 28

ZERO = Decimal("0")
CENT = Decimal("0.01")
GB_PER_TB = Decimal("1024")
DAYS_MONTH = Decimal("30")
DAYS_YEAR = Decimal("365")

REF_PATTERN = re.compile(r"\{\{\s*ref\(\s*['\"]([^'\"]+)['\"]\s*\)\s*\}\}", re.IGNORECASE)
SOURCE_PATTERN = re.compile(
    r"\{\{\s*source\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]([^'\"]+)['\"]\s*\)\s*\}\}", re.IGNORECASE
)
SELECT_STAR_PATTERN = re.compile(r"\bselect\s+\*", re.IGNORECASE)
CROSS_JOIN_PATTERN = re.compile(r"\bcross\s+join\b", re.IGNORECASE)
ORDER_BY_PATTERN = re.compile(r"\border\s+by\b", re.IGNORECASE)
LEADING_WILDCARD_PATTERN = re.compile(r"\blike\s+['\"]%", re.IGNORECASE)


def to_dec(val: Any, default: str = "0") -> Decimal:
    if val is None or val == "":
        return Decimal(default)
    return Decimal(str(val))


def q2(val: Decimal) -> Decimal:
    return val.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str
    penalty: int
    title: str
    detail: str
    recommendation: str


def build_sample_project() -> Dict[str, Any]:
    return {
        "project_name": "Core Revenue Analytics (BigQuery + dbt)",
        "warehouse": "bigquery",
        "bigquery_price_per_tb_usd": "6.25",
        "snowflake_credit_price_usd": "3.00",
        "models": [
            {
                "name": "stg_events",
                "materialization": "view",
                "sql": "SELECT event_id, user_id, event_ts, revenue_usd FROM {{ source('raw_app', 'events') }}",
                "runs_per_day": 24,
                "avg_bytes_scanned_gb": "12.0",
                "avg_warehouse_credits_per_run": "0.05",
                "partition_by": "DATE(event_ts)",
                "cluster_by": ["user_id"],
                "has_tests": True,
                "has_description": True,
                "downstream_consumers": ["fct_orders"],
            },
            {
                "name": "fct_orders",
                "materialization": "table",
                "sql": "SELECT * FROM {{ ref('stg_events') }} CROSS JOIN {{ source('raw_app', 'fx_rates') }} ORDER BY event_ts DESC",
                "runs_per_day": 24,
                "avg_bytes_scanned_gb": "320.0",
                "avg_warehouse_credits_per_run": "1.80",
                "partition_by": "",
                "cluster_by": [],
                "has_tests": False,
                "has_description": False,
                "downstream_consumers": ["mart_exec_revenue"],
            },
            {
                "name": "mart_exec_revenue",
                "materialization": "incremental",
                "sql": "SELECT DATE(event_ts) AS dt, SUM(revenue_usd) AS rev FROM {{ ref('fct_orders') }} GROUP BY 1",
                "runs_per_day": 4,
                "avg_bytes_scanned_gb": "18.0",
                "avg_warehouse_credits_per_run": "0.10",
                "partition_by": "dt",
                "cluster_by": ["dt"],
                "has_tests": True,
                "has_description": True,
                "downstream_consumers": ["Looker Exec Dashboard"],
            },
            {
                "name": "tmp_legacy_cohort_backup",
                "materialization": "table",
                "sql": "SELECT user_id, event_ts FROM {{ ref('stg_events') }}",
                "runs_per_day": 4,
                "avg_bytes_scanned_gb": "40.0",
                "avg_warehouse_credits_per_run": "0.25",
                "partition_by": "DATE(event_ts)",
                "cluster_by": [],
                "has_tests": True,
                "has_description": True,
                "downstream_consumers": [],
            },
        ],
    }


def _detect_cycles(graph: Dict[str, List[str]]) -> List[List[str]]:
    visited: Set[str] = set()
    in_stack: Set[str] = set()
    cycles: List[List[str]] = []

    def dfs(node: str, path: List[str]) -> None:
        visited.add(node)
        in_stack.add(node)
        for nxt in graph.get(node, []):
            if nxt not in graph:
                continue
            if nxt not in visited:
                dfs(nxt, path + [nxt])
            elif nxt in in_stack:
                idx = path.index(nxt) if nxt in path else 0
                cycles.append(path[idx:] + [nxt])
        in_stack.remove(node)

    for n in sorted(graph.keys()):
        if n not in visited:
            dfs(n, [n])
    return cycles


def analyze_project(data: Dict[str, Any]) -> Dict[str, Any]:
    project_name = str(data.get("project_name", "Unnamed dbt Project"))
    warehouse = str(data.get("warehouse", "bigquery")).lower().strip()
    bq_price_tb = to_dec(data.get("bigquery_price_per_tb_usd", "6.25"))
    sf_credit_price = to_dec(data.get("snowflake_credit_price_usd", "3.00"))
    models_raw: List[Dict[str, Any]] = data.get("models", [])

    # Extract lineage edges
    ref_graph: Dict[str, List[str]] = {}
    referenced_by: Dict[str, Set[str]] = {}
    lineage_edges: List[Tuple[str, str]] = []

    for m in models_raw:
        m_name = str(m.get("name", "")).strip()
        sql = str(m.get("sql", ""))
        refs = sorted(set(REF_PATTERN.findall(sql)))
        sources = sorted(set(f"src_{s}_{t}" for s, t in SOURCE_PATTERN.findall(sql)))
        ref_graph[m_name] = refs
        for r in refs:
            referenced_by.setdefault(r, set()).add(m_name)
            lineage_edges.append((r, m_name))
        for src in sources:
            lineage_edges.append((src, m_name))

    cycles = _detect_cycles(ref_graph)

    # Evaluate models
    model_results: List[Dict[str, Any]] = []
    total_monthly_cost = ZERO
    total_monthly_savings = ZERO

    select_star_hotspots: List[str] = []
    full_refresh_large: List[str] = []
    unpartitioned_large: List[str] = []
    sql_antipatterns: List[str] = []
    missing_governance: List[str] = []
    orphan_tables: List[str] = []

    for m in models_raw:
        name = str(m.get("name", "unnamed_model")).strip()
        mat = str(m.get("materialization", "table")).lower().strip()
        sql = str(m.get("sql", ""))
        runs_day = to_dec(m.get("runs_per_day", "1"))
        scan_gb = to_dec(m.get("avg_bytes_scanned_gb", "0"))
        credits_run = to_dec(m.get("avg_warehouse_credits_per_run", "0"))
        partition_by = str(m.get("partition_by", "")).strip()
        cluster_by = [str(c).strip() for c in m.get("cluster_by", []) if str(c).strip()]
        has_tests = bool(m.get("has_tests", False))
        has_desc = bool(m.get("has_description", False))
        ext_consumers = [str(c).strip() for c in m.get("downstream_consumers", []) if str(c).strip()]
        in_dag_consumers = sorted(referenced_by.get(name, set()))
        total_consumers = len(ext_consumers) + len(in_dag_consumers)

        if warehouse == "snowflake":
            cost_per_run = credits_run * sf_credit_price
        else:
            cost_per_run = (scan_gb / GB_PER_TB) * bq_price_tb

        daily_cost = q2(cost_per_run * runs_day)
        monthly_cost = q2(daily_cost * DAYS_MONTH)
        annual_cost = q2(daily_cost * DAYS_YEAR)
        total_monthly_cost += monthly_cost

        # Estimate optimization savings
        savings_factor = ZERO
        if mat == "table" and (scan_gb >= Decimal("100") or credits_run >= Decimal("1.0")):
            full_refresh_large.append(f"{name} (${monthly_cost}/mo)")
            savings_factor += Decimal("0.60")

        if SELECT_STAR_PATTERN.search(sql) and (scan_gb >= Decimal("25") or runs_day >= Decimal("4")):
            select_star_hotspots.append(f"{name} ({scan_gb} GB, {int(runs_day)}x/day)")
            savings_factor += Decimal("0.15")

        if scan_gb >= Decimal("50") and not partition_by and not cluster_by:
            unpartitioned_large.append(f"{name} ({scan_gb} GB)")
            savings_factor += Decimal("0.15")

        anti_hits: List[str] = []
        if CROSS_JOIN_PATTERN.search(sql):
            anti_hits.append("CROSS JOIN")
        if ORDER_BY_PATTERN.search(sql) and total_consumers > 0:
            anti_hits.append("ORDER BY in non-terminal model")
        if LEADING_WILDCARD_PATTERN.search(sql):
            anti_hits.append("leading-wildcard LIKE")
        if anti_hits:
            sql_antipatterns.append(f"{name} ({', '.join(anti_hits)})")

        if total_consumers > 0 and (not has_tests or not has_desc):
            missing_governance.append(name)

        if mat in ("table", "incremental") and total_consumers == 0:
            orphan_tables.append(f"{name} (${monthly_cost}/mo)")
            savings_factor = Decimal("1.00")

        savings_factor = min(Decimal("0.85"), savings_factor) if name not in [o.split(" ")[0] for o in orphan_tables] else Decimal("1.00")
        est_monthly_savings = q2(monthly_cost * savings_factor)
        total_monthly_savings += est_monthly_savings

        model_results.append(
            {
                "name": name,
                "materialization": mat,
                "runs_per_day": int(runs_day),
                "avg_bytes_scanned_gb": str(q2(scan_gb)),
                "monthly_cost_usd": str(monthly_cost),
                "annual_cost_usd": str(annual_cost),
                "est_monthly_savings_usd": str(est_monthly_savings),
                "partitioned": bool(partition_by),
                "clustered": bool(cluster_by),
                "downstream_count": total_consumers,
                "refs": ref_graph.get(name, []),
            }
        )

    model_results.sort(key=lambda x: to_dec(x["monthly_cost_usd"]), reverse=True)

    # 6 FinOps & Lineage Rules (DBT-001 to DBT-006)
    findings: List[Finding] = []

    if select_star_hotspots or cycles:
        parts = []
        if select_star_hotspots:
            parts.append(f"SELECT * on high-cost models: {', '.join(select_star_hotspots)}")
        if cycles:
            cycle_strs = [" -> ".join(c) for c in cycles]
            parts.append(f"Circular DAG ref() cycles: {', '.join(cycle_strs)}")
        findings.append(
            Finding(
                rule_id="DBT-001",
                severity="CRITICAL",
                penalty=25,
                title="High-Cost SELECT * Scan or Circular DAG Dependency",
                detail="; ".join(parts) + ".",
                recommendation="Project only required columns to cut columnar storage scan bytes and break any circular ref() cycles.",
            )
        )

    if full_refresh_large:
        findings.append(
            Finding(
                rule_id="DBT-002",
                severity="HIGH",
                penalty=15,
                title="Full-Refresh Table Materialization on Large Model",
                detail=f"Large models rebuilt from scratch on every run: {', '.join(full_refresh_large)}.",
                recommendation="Convert to materialized='incremental' with unique_key and incremental_strategy='merge' or 'insert_overwrite'.",
            )
        )

    if unpartitioned_large:
        findings.append(
            Finding(
                rule_id="DBT-003",
                severity="HIGH",
                penalty=15,
                title="Missing Partitioning / Clustering on Large Fact Table",
                detail=f"Tables scanning >=50 GB lack partition_by and cluster_by keys: {', '.join(unpartitioned_large)}.",
                recommendation="Add date/timestamp partition_by and high-cardinality filter columns to cluster_by to enable partition pruning.",
            )
        )

    if sql_antipatterns:
        findings.append(
            Finding(
                rule_id="DBT-004",
                severity="MEDIUM",
                penalty=10,
                title="Warehouse SQL Compute Anti-Patterns Detected",
                detail=f"Expensive SQL constructs detected: {', '.join(sql_antipatterns)}.",
                recommendation="Eliminate CROSS JOIN explosions, remove ORDER BY from intermediate models, and avoid leading-wildcard LIKE filters.",
            )
        )

    if missing_governance:
        findings.append(
            Finding(
                rule_id="DBT-005",
                severity="MEDIUM",
                penalty=10,
                title="Missing dbt Schema Tests or Documentation",
                detail=f"Downstream-consumed models lack tests or descriptions: {', '.join(missing_governance)}.",
                recommendation="Add not_null and unique schema tests plus model descriptions in schema.yml before promoting to production.",
            )
        )

    if orphan_tables:
        findings.append(
            Finding(
                rule_id="DBT-006",
                severity="LOW",
                penalty=5,
                title="Orphan Materialized Tables Burning Compute",
                detail=f"Materialized tables have zero downstream consumers: {', '.join(orphan_tables)}.",
                recommendation="Deprecate or archive unused tables to recover 100% of their scheduled warehouse compute cost.",
            )
        )

    score = max(0, 100 - sum(f.penalty for f in findings))
    if score >= 90:
        grade = "A (FinOps-Optimized Warehouse)"
    elif score >= 75:
        grade = "B (Solid DAG — Minor Cost Savings Available)"
    elif score >= 55:
        grade = "C (Material Warehouse Spend Leakage)"
    else:
        grade = "D (Critical Runaway Query & DAG Risk)"

    # Build Mermaid lineage graph
    mermaid_lines = ["flowchart LR"]
    for src, dst in sorted(set(lineage_edges)):
        safe_src = re.sub(r"[^a-zA-Z0-9_]", "_", src)
        safe_dst = re.sub(r"[^a-zA-Z0-9_]", "_", dst)
        mermaid_lines.append(f'    {safe_src}["{src}"] --> {safe_dst}["{dst}"]')
    if len(mermaid_lines) == 1:
        mermaid_lines.append('    no_edges["No ref() or source() edges detected"]')
    mermaid_graph = "\n".join(mermaid_lines)

    return {
        "project_name": project_name,
        "warehouse": warehouse,
        "finops_score": score,
        "grade": grade,
        "summary": {
            "total_models": len(model_results),
            "monthly_spend_usd": str(q2(total_monthly_cost)),
            "annual_spend_usd": str(q2(total_monthly_cost * Decimal("12"))),
            "est_monthly_savings_usd": str(q2(total_monthly_savings)),
            "est_annual_savings_usd": str(q2(total_monthly_savings * Decimal("12"))),
            "circular_cycles_detected": len(cycles),
            "orphan_tables_count": len(orphan_tables),
        },
        "models": model_results,
        "mermaid_lineage": mermaid_graph,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines: List[str] = [
        f"# dbt, Snowflake & BigQuery SQL Cost & Lineage Audit — {report['project_name']}",
        "",
        f"**Warehouse:** `{report['warehouse'].upper()}` | **Warehouse FinOps Score:** `{report['finops_score']}/100` — **{report['grade']}**",
        "",
        "## 1. Cloud Warehouse Spend & Savings Summary",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Total Models Audited | {s['total_models']} |",
        f"| Estimated Monthly Warehouse Spend | ${s['monthly_spend_usd']} |",
        f"| Estimated Annual Warehouse Spend | ${s['annual_spend_usd']} |",
        f"| Estimated Monthly Savings Opportunity | **+${s['est_monthly_savings_usd']}** |",
        f"| Estimated Annual Savings Opportunity | **+${s['est_annual_savings_usd']}** |",
        f"| Circular DAG Cycles | {s['circular_cycles_detected']} |",
        f"| Orphan Materialized Tables | {s['orphan_tables_count']} |",
        "",
        "## 2. Per-Model Cost Breakdown (Ranked by Monthly Spend)",
        "| Model | Materialization | Runs/Day | Avg Scan (GB) | Monthly Cost | Est. Monthly Savings | Partitioned |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for m in report["models"]:
        lines.append(
            f"| `{m['name']}` | `{m['materialization']}` | {m['runs_per_day']} | "
            f"{m['avg_bytes_scanned_gb']} | ${m['monthly_cost_usd']} | ${m['est_monthly_savings_usd']} | "
            f"{'YES' if m['partitioned'] else 'NO'} |"
        )

    lines.extend(
        [
            "",
            "## 3. Extracted dbt DAG Lineage Graph",
            "```mermaid",
            report["mermaid_lineage"],
            "```",
            "",
            "## 4. FinOps & Governance Findings (`DBT-001` to `DBT-006`)",
        ]
    )
    if not report["findings"]:
        lines.append("- **PASS:** Zero warehouse FinOps or lineage issues detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for dbt, Snowflake & BigQuery SQL Cost & Lineage Optimizer...")
    passed = 0

    # Test 1: Clean incremental, partitioned, tested dbt project -> 100/100
    t1 = {
        "project_name": "Clean Snowflake DAG",
        "warehouse": "snowflake",
        "snowflake_credit_price_usd": "3.00",
        "models": [
            {
                "name": "stg_orders",
                "materialization": "view",
                "sql": "SELECT order_id, order_dt, total_usd FROM {{ source('erp', 'orders') }}",
                "runs_per_day": 4,
                "avg_bytes_scanned_gb": "5.0",
                "avg_warehouse_credits_per_run": "0.05",
                "partition_by": "order_dt",
                "cluster_by": ["order_dt"],
                "has_tests": True,
                "has_description": True,
                "downstream_consumers": ["fct_revenue"],
            },
            {
                "name": "fct_revenue",
                "materialization": "incremental",
                "sql": "SELECT order_dt, SUM(total_usd) AS rev FROM {{ ref('stg_orders') }} GROUP BY 1",
                "runs_per_day": 4,
                "avg_bytes_scanned_gb": "10.0",
                "avg_warehouse_credits_per_run": "0.10",
                "partition_by": "order_dt",
                "cluster_by": ["order_dt"],
                "has_tests": True,
                "has_description": True,
                "downstream_consumers": ["BI Dashboard"],
            },
        ],
    }
    r1 = analyze_project(t1)
    assert r1["finops_score"] == 100, f"Expected 100, got {r1['finops_score']} ({r1['findings']})"
    assert r1["summary"]["monthly_spend_usd"] == "54.00"  # (0.05+0.10)*3*4*30 = 54.00
    passed += 1
    print("  [PASS] Test 1: Clean Snowflake incremental DAG scores 100/100 with exact $54.00/mo cost")

    # Test 2: Sample BigQuery project triggers all 6 rules (DBT-001 to DBT-006)
    r2 = analyze_project(build_sample_project())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    expected_all = {"DBT-001", "DBT-002", "DBT-003", "DBT-004", "DBT-005", "DBT-006"}
    assert expected_all == rules2, f"Expected {expected_all}, got {rules2}"
    assert r2["finops_score"] == 20
    passed += 1
    print("  [PASS] Test 2: All 6 warehouse FinOps rules (DBT-001 to DBT-006) triggered on sample BigQuery project")

    # Test 3: Circular ref() DAG cycle detection
    t3 = {
        "project_name": "Cycle Test",
        "warehouse": "bigquery",
        "models": [
            {"name": "m_a", "materialization": "view", "sql": "SELECT id FROM {{ ref('m_b') }}", "runs_per_day": 1, "avg_bytes_scanned_gb": "1", "has_tests": True, "has_description": True, "downstream_consumers": ["x"]},
            {"name": "m_b", "materialization": "view", "sql": "SELECT id FROM {{ ref('m_a') }}", "runs_per_day": 1, "avg_bytes_scanned_gb": "1", "has_tests": True, "has_description": True, "downstream_consumers": ["x"]},
        ],
    }
    r3 = analyze_project(t3)
    assert r3["summary"]["circular_cycles_detected"] >= 1
    assert "DBT-001" in {f["rule_id"] for f in r3["findings"]}
    passed += 1
    print("  [PASS] Test 3: Circular dbt ref() dependency cycle detected via DFS")

    # Test 4: Mermaid lineage graph contains extracted ref() and source() edges
    assert "flowchart LR" in r2["mermaid_lineage"]
    assert "stg_events" in r2["mermaid_lineage"] and "fct_orders" in r2["mermaid_lineage"]
    passed += 1
    print("  [PASS] Test 4: Mermaid DAG lineage diagram generation verified")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "dbt_cost_audit.md"
        js_p = tmp / "dbt_cost_audit.json"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        assert md_p.exists() and "```mermaid" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["summary"]["total_models"] == 4
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON report exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="dbt, Snowflake & BigQuery SQL Cost & Lineage Optimizer (100% Offline, Exact Decimal Math)"
    )
    parser.add_argument("--input", type=str, help="Path to input dbt/warehouse project JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample dbt warehouse project JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_project(), indent=2), encoding="utf-8")
        print(f"Sample dbt project written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = analyze_project(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"Warehouse FinOps audit complete: {report['project_name']} | Score: {report['finops_score']}/100 | Est. Annual Savings: ${report['summary']['est_annual_savings_usd']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
