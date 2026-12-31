#!/usr/bin/env python3
"""
CI/CD DORA Metrics, Deploy Frequency & Lead-Time Analyzer
Zero-dependency, 100% offline Python 3.10+ Engineering Productivity engine using exact Decimal math.
Computes Deployment Frequency, Lead Time for Changes, Change Failure Rate (CFR), and MTTR,
benchmarks teams into Elite/High/Medium/Low tiers, and audits 6 delivery rules (DORA-001 to DORA-006).
"""

from __future__ import annotations

import argparse
import dataclasses
import decimal
from decimal import Decimal, ROUND_HALF_UP
import json
import math
import pathlib
import sys
import tempfile
from typing import Any, Dict, List, Optional

decimal.getcontext().prec = 28

ZERO = Decimal("0")
HUNDRED = Decimal("100")
SEVEN = Decimal("7")
CENT = Decimal("0.01")


def to_dec(val: Any, default: str = "0") -> Decimal:
    if val is None or val == "":
        return Decimal(default)
    return Decimal(str(val))


def q2(val: Decimal) -> Decimal:
    return val.quantize(CENT, rounding=ROUND_HALF_UP)


def median_dec(values: List[Decimal]) -> Decimal:
    if not values:
        return ZERO
    s = sorted(values)
    n = len(s)
    mid = n // 2
    if n % 2 == 1:
        return q2(s[mid])
    return q2((s[mid - 1] + s[mid]) / Decimal("2"))


def p95_dec(values: List[Decimal]) -> Decimal:
    if not values:
        return ZERO
    s = sorted(values)
    idx = max(0, min(len(s) - 1, math.ceil(0.95 * len(s)) - 1))
    return q2(s[idx])


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str
    penalty: int
    title: str
    detail: str
    recommendation: str


def build_sample_deploys() -> Dict[str, Any]:
    return {
        "team_name": "Core Platform Checkout Squad",
        "period_days": 30,
        "deployments": [
            {"deploy_id": "dep-101", "lead_time_hours": "210.0", "failed": True, "recovery_time_hours": "36.0", "pr_lines_changed": 920, "ci_duration_minutes": "28.0", "had_automated_rollback": False},
            {"deploy_id": "dep-102", "lead_time_hours": "180.0", "failed": False, "recovery_time_hours": "0.0", "pr_lines_changed": 640, "ci_duration_minutes": "24.0", "had_automated_rollback": False},
            {"deploy_id": "dep-103", "lead_time_hours": "240.0", "failed": True, "recovery_time_hours": "28.0", "pr_lines_changed": 810, "ci_duration_minutes": "32.0", "had_automated_rollback": False},
        ],
    }


def _dora_tier(deploys_per_day: Decimal, med_lead_h: Decimal, cfr_pct: Decimal, mttr_h: Decimal) -> str:
    if deploys_per_day >= Decimal("1.0") and med_lead_h <= Decimal("24.0") and cfr_pct <= Decimal("5.0") and mttr_h <= Decimal("1.0"):
        return "ELITE"
    if deploys_per_day >= Decimal("0.14") and med_lead_h <= Decimal("168.0") and cfr_pct <= Decimal("10.0") and mttr_h <= Decimal("24.0"):
        return "HIGH"
    if deploys_per_day >= Decimal("0.03") and med_lead_h <= Decimal("720.0") and cfr_pct <= Decimal("15.0") and mttr_h <= Decimal("168.0"):
        return "MEDIUM"
    return "LOW"


def analyze_dora(data: Dict[str, Any]) -> Dict[str, Any]:
    team = str(data.get("team_name", "Unnamed Engineering Team"))
    period_days = max(1, int(data.get("period_days") or 30))
    deploys: List[Dict[str, Any]] = data.get("deployments", [])

    total_deploys = len(deploys)
    deploys_per_day = q2(Decimal(total_deploys) / Decimal(period_days))
    deploys_per_week = q2((Decimal(total_deploys) / Decimal(period_days)) * SEVEN)

    lead_times = [to_dec(d.get("lead_time_hours", "0")) for d in deploys]
    med_lead = median_dec(lead_times)
    p95_lead = p95_dec(lead_times)

    failed_deploys = [d for d in deploys if bool(d.get("failed", False))]
    failed_count = len(failed_deploys)
    cfr_pct = q2((Decimal(failed_count) / Decimal(total_deploys)) * HUNDRED) if total_deploys > 0 else ZERO

    rec_times = [to_dec(d.get("recovery_time_hours", "0")) for d in failed_deploys]
    mttr_h = q2(sum(rec_times, ZERO) / Decimal(len(rec_times))) if rec_times else ZERO

    pr_sizes = [to_dec(d.get("pr_lines_changed", "0")) for d in deploys]
    avg_pr_lines = q2(sum(pr_sizes, ZERO) / Decimal(total_deploys)) if total_deploys > 0 else ZERO

    ci_mins = [to_dec(d.get("ci_duration_minutes", "0")) for d in deploys]
    avg_ci_min = q2(sum(ci_mins, ZERO) / Decimal(total_deploys)) if total_deploys > 0 else ZERO

    auto_rb_count = sum(1 for d in deploys if bool(d.get("had_automated_rollback", False)))
    auto_rb_pct = q2((Decimal(auto_rb_count) / Decimal(total_deploys)) * HUNDRED) if total_deploys > 0 else ZERO

    tier = _dora_tier(deploys_per_day, med_lead, cfr_pct, mttr_h)

    findings: List[Finding] = []

    if cfr_pct > Decimal("15.00"):
        findings.append(
            Finding(
                rule_id="DORA-001",
                severity="CRITICAL",
                penalty=25,
                title="Elevated Change Failure Rate (>15%)",
                detail=f"Change Failure Rate is {cfr_pct}% ({failed_count}/{total_deploys} deploys failed).",
                recommendation="Add automated smoke/contract tests, canary rollouts, and smaller PR batches before production promotion.",
            )
        )

    if mttr_h > Decimal("24.00"):
        findings.append(
            Finding(
                rule_id="DORA-002",
                severity="HIGH",
                penalty=15,
                title="Slow Mean Time to Recovery (>24h)",
                detail=f"Average incident MTTR is {mttr_h} hours (target <= 1h Elite / <= 24h High).",
                recommendation="Enable 1-click automated rollbacks, feature-flag kill switches, and runbook-linked SLO alerts.",
            )
        )

    if med_lead > Decimal("168.00"):
        findings.append(
            Finding(
                rule_id="DORA-003",
                severity="HIGH",
                penalty=15,
                title="Bottlenecked Lead Time for Changes (>1 Week)",
                detail=f"Median commit-to-production lead time is {med_lead} hours (p95: {p95_lead}h).",
                recommendation="Adopt trunk-based development, enforce <24h PR review SLAs, and remove manual release-train gates.",
            )
        )

    if deploys_per_week < Decimal("1.00"):
        findings.append(
            Finding(
                rule_id="DORA-004",
                severity="MEDIUM",
                penalty=10,
                title="Low Deployment Frequency (<1/Week)",
                detail=f"Team deployed only {deploys_per_week} times/week ({total_deploys} deploys in {period_days}d).",
                recommendation="Decouple deployment from release via feature flags and ship small continuous increments daily.",
            )
        )

    if avg_pr_lines > Decimal("500.00"):
        findings.append(
            Finding(
                rule_id="DORA-005",
                severity="MEDIUM",
                penalty=10,
                title="Oversized PR Batch Size (>500 Lines Changed)",
                detail=f"Average PR size is {avg_pr_lines} lines changed (recommended <= 250-400 lines).",
                recommendation="Split large features into stacked PRs behind feature flags to accelerate reviews and slash CFR.",
            )
        )

    if avg_ci_min > Decimal("20.00") or auto_rb_pct < Decimal("50.00"):
        reasons = []
        if avg_ci_min > Decimal("20.00"):
            reasons.append(f"average CI pipeline takes {avg_ci_min} min (>20m budget)")
        if auto_rb_pct < Decimal("50.00"):
            reasons.append(f"only {auto_rb_pct}% of deploys have automated rollback enabled")
        findings.append(
            Finding(
                rule_id="DORA-006",
                severity="LOW",
                penalty=5,
                title="Slow CI Feedback Loop or Missing Automated Rollbacks",
                detail="; ".join(reasons).capitalize() + ".",
                recommendation="Parallelize CI test shards with dependency caching and configure automatic health-check rollbacks.",
            )
        )

    score = max(0, 100 - sum(f.penalty for f in findings))
    if score >= 90:
        grade = "A (Elite Continuous Delivery)"
    elif score >= 75:
        grade = "B (High-Performing Delivery Team)"
    elif score >= 55:
        grade = "C (Batching & Stability Bottlenecks)"
    else:
        grade = "D (Critical Delivery Velocity & Reliability Risk)"

    return {
        "team_name": team,
        "period_days": period_days,
        "dora_tier": tier,
        "delivery_score": score,
        "grade": grade,
        "metrics": {
            "total_deployments": total_deploys,
            "deploys_per_day": str(deploys_per_day),
            "deploys_per_week": str(deploys_per_week),
            "median_lead_time_hours": str(med_lead),
            "p95_lead_time_hours": str(p95_lead),
            "change_failure_rate_pct": str(cfr_pct),
            "mttr_hours": str(mttr_h),
            "avg_pr_lines_changed": str(avg_pr_lines),
            "avg_ci_duration_minutes": str(avg_ci_min),
            "automated_rollback_pct": str(auto_rb_pct),
        },
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    m = report["metrics"]
    lines: List[str] = [
        f"# CI/CD DORA Metrics & Delivery Scorecard — {report['team_name']}",
        "",
        f"**Period:** `{report['period_days']} days` | **Google DORA Tier:** **`{report['dora_tier']}`** | **Delivery Score:** `{report['delivery_score']}/100` — **{report['grade']}**",
        "",
        "## 1. Core DORA & Engineering Velocity Metrics",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Total Deployments | {m['total_deployments']} |",
        f"| Deployment Frequency | {m['deploys_per_day']}/day ({m['deploys_per_week']}/week) |",
        f"| Lead Time for Changes (Median / p95) | {m['median_lead_time_hours']}h / {m['p95_lead_time_hours']}h |",
        f"| Change Failure Rate (CFR) | {m['change_failure_rate_pct']}% |",
        f"| Mean Time to Recovery (MTTR) | {m['mttr_hours']}h |",
        f"| Avg PR Batch Size | {m['avg_pr_lines_changed']} lines |",
        f"| Avg CI Duration | {m['avg_ci_duration_minutes']} min |",
        f"| Automated Rollback Coverage | {m['automated_rollback_pct']}% |",
        "",
        "## 2. Delivery Bottleneck Findings (`DORA-001` to `DORA-006`)",
    ]
    if not report["findings"]:
        lines.append("- **PASS:** Zero DORA delivery bottlenecks detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for CI/CD DORA Metrics, Deploy Frequency & Lead-Time Analyzer...")
    passed = 0

    # Test 1: Elite continuous delivery team -> ELITE tier & 100/100
    t1 = {
        "team_name": "Elite SRE Squad",
        "period_days": 5,
        "deployments": [
            {"deploy_id": f"d{i}", "lead_time_hours": "4.0", "failed": False, "recovery_time_hours": "0", "pr_lines_changed": 140, "ci_duration_minutes": "8.0", "had_automated_rollback": True}
            for i in range(6)
        ],
    }
    r1 = analyze_dora(t1)
    assert r1["delivery_score"] == 100, f"Expected 100, got {r1['delivery_score']} ({r1['findings']})"
    assert r1["dora_tier"] == "ELITE"
    passed += 1
    print("  [PASS] Test 1: Elite team scores 100/100 (ELITE DORA tier)")

    # Test 2: Sample bottlenecked team triggers all 6 DORA rules (DORA-001 to DORA-006)
    r2 = analyze_dora(build_sample_deploys())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    expected_all = {"DORA-001", "DORA-002", "DORA-003", "DORA-004", "DORA-005", "DORA-006"}
    assert expected_all == rules2, f"Expected {expected_all}, got {rules2}"
    assert r2["dora_tier"] == "LOW"
    passed += 1
    print("  [PASS] Test 2: All 6 DORA bottleneck rules (DORA-001 to DORA-006) detected accurately")

    # Test 3: Exact Decimal CFR (2/3 = 66.67%) & MTTR ((36+28)/2 = 32.00h)
    assert r2["metrics"]["change_failure_rate_pct"] == "66.67"
    assert r2["metrics"]["mttr_hours"] == "32.00"
    passed += 1
    print("  [PASS] Test 3: Exact Decimal CFR (66.67%) & MTTR (32.00h) verified")

    # Test 4: Median lead time exact check (sorted [180, 210, 240] -> 210.00h)
    assert r2["metrics"]["median_lead_time_hours"] == "210.00"
    passed += 1
    print("  [PASS] Test 4: Exact median lead time (210.00h) verified")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "dora_metrics_report.md"
        js_p = tmp / "dora_metrics_report.json"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        assert md_p.exists() and "Core Platform Checkout Squad" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["dora_tier"] == "LOW"
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON DORA report exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="CI/CD DORA Metrics, Deploy Frequency & Lead-Time Analyzer (100% Offline, Exact Decimal Math)"
    )
    parser.add_argument("--input", type=str, help="Path to input deployment log JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample DORA deployment log JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_deploys(), indent=2), encoding="utf-8")
        print(f"Sample DORA deployment log written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = analyze_dora(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"DORA analysis complete: {report['team_name']} | Tier: {report['dora_tier']} | Score: {report['delivery_score']}/100"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
