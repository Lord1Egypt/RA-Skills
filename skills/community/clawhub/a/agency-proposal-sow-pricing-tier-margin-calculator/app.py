#!/usr/bin/env python3
"""
Agency Proposal, SOW, Pricing-Tier & Margin Calculator
Zero-dependency, 100% offline agency deal-desk margin & SOW generator using Decimal math.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional


TWO_DP = Decimal("0.01")
PENALTIES = {
    "CRITICAL": 35,
    "HIGH": 20,
    "MEDIUM": 10,
}


@dataclass
class DealFinding:
    rule_id: str
    severity: str
    title: str
    evidence: str
    remediation: str


def _d(val: Any) -> Decimal:
    return Decimal(str(val))


def _q2(val: Decimal) -> float:
    return float(val.quantize(TWO_DP, rounding=ROUND_HALF_UP))


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to access symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def analyze_deal(deal: Dict[str, Any]) -> Dict[str, Any]:
    roles = deal.get("team_effort", []) or []
    base_labor_cost = Decimal("0")
    total_hours = Decimal("0")
    for r in roles:
        hrs = _d(r.get("hours", "0"))
        cost_hr = _d(r.get("internal_cost_per_hour", "0"))
        total_hours += hrs
        base_labor_cost += hrs * cost_hr

    direct_expenses = _d(deal.get("direct_expenses_usd", "0"))
    buffer_pct = _d(deal.get("contingency_buffer_pct", "0"))
    buffered_cost = (base_labor_cost + direct_expenses) * (Decimal("1") + buffer_pct / Decimal("100"))

    quoted_price = _d(deal.get("quoted_price_usd", "0"))
    gross_profit = quoted_price - buffered_cost
    gross_margin_pct = (gross_profit / quoted_price * Decimal("100")) if quoted_price > 0 else Decimal("0")
    effective_hr_rate = (quoted_price / total_hours) if total_hours > 0 else Decimal("0")

    # Recommended 3-tier pricing anchored to target 55% margin if quoted is too low
    min_healthy_price = buffered_cost / Decimal("0.45") if buffered_cost > 0 else quoted_price
    core_price = max(quoted_price, min_healthy_price)
    tiers = {
        "core_tier_usd": _q2(core_price),
        "growth_recommended_usd": _q2(core_price * Decimal("1.35")),
        "enterprise_priority_usd": _q2(core_price * Decimal("1.85")),
    }

    findings: List[DealFinding] = []

    # AGY-001: Gross Margin >= 45%
    if gross_margin_pct < Decimal("45"):
        findings.append(
            DealFinding(
                "AGY-001",
                "CRITICAL",
                f"Low agency gross margin ({_q2(gross_margin_pct)}% < 45% floor)",
                f"quoted=${_q2(quoted_price)}, buffered_cost=${_q2(buffered_cost)}",
                f"Raise fixed fee to at least ${_q2(min_healthy_price):,.2f} or trim deliverables to protect >= 45% gross margin.",
            )
        )

    # AGY-002: Upfront deposit >= 30%
    milestones = deal.get("payment_milestones", []) or []
    deposit_pct = _d(milestones[0].get("percent", "0")) if milestones else Decimal("0")
    if deposit_pct < Decimal("30"):
        findings.append(
            DealFinding(
                "AGY-002",
                "HIGH",
                f"Upfront deposit ({_q2(deposit_pct)}%) below 30% cashflow safety minimum",
                f"first_milestone_pct={_q2(deposit_pct)}%",
                "Require 40%-50% upfront deposit upon SOW signing before kickoff.",
            )
        )

    # AGY-003: Contingency buffer >= 15% & bounded revision rounds (1..3)
    rev_rounds = int(deal.get("max_revision_rounds", 0))
    if buffer_pct < Decimal("15") or not (1 <= rev_rounds <= 3):
        findings.append(
            DealFinding(
                "AGY-003",
                "HIGH",
                "Insufficient scope-creep buffer (<15%) or unbounded revision rounds",
                f"contingency_buffer_pct={_q2(buffer_pct)}%, max_revision_rounds={rev_rounds}",
                "Include a 15%-20% contingency buffer and cap revisions at 2 rounds per deliverable.",
            )
        )

    # AGY-004: Explicit Out-of-Scope Exclusions (>= 2)
    exclusions = deal.get("out_of_scope_exclusions", []) or []
    if len(exclusions) < 2:
        findings.append(
            DealFinding(
                "AGY-004",
                "MEDIUM",
                f"Fewer than 2 explicit out-of-scope exclusions ({len(exclusions)} listed)",
                f"exclusions_count={len(exclusions)}",
                "Document at least 2 concrete out-of-scope items (e.g., third-party API fees, post-launch hosting) in the SOW.",
            )
        )

    # AGY-005: Milestone payment schedule sums to 100%
    ms_sum = sum((_d(m.get("percent", "0")) for m in milestones), Decimal("0"))
    if ms_sum != Decimal("100"):
        findings.append(
            DealFinding(
                "AGY-005",
                "MEDIUM",
                f"Payment milestone schedule sums to {_q2(ms_sum)}% instead of 100%",
                f"milestone_sum_pct={_q2(ms_sum)}%",
                "Reconcile payment milestones so they total exactly 100% (e.g., 50% Kickoff / 30% Beta / 20% Handover).",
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
        verdict = "DEAL_APPROVED"
    elif score >= 60 and crit_count == 0:
        verdict = "ADJUST_TERMS"
    else:
        verdict = "MARGIN_RISK_BLOCKED"

    return {
        "client_name": deal.get("client_name", "Unnamed Client"),
        "project_title": deal.get("project_title", "Unnamed Engagement"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "total_hours": _q2(total_hours),
            "buffered_delivery_cost_usd": _q2(buffered_cost),
            "quoted_price_usd": _q2(quoted_price),
            "gross_profit_usd": _q2(gross_profit),
            "gross_margin_pct": _q2(gross_margin_pct),
            "effective_hourly_rate_usd": _q2(effective_hr_rate),
            "deal_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "three_tier_pricing": tiers,
        "findings": [asdict(f) for f in findings],
    }


def render_sow_markdown(deal: Dict[str, Any], analysis: Dict[str, Any]) -> str:
    s = analysis["summary"]
    t = analysis["three_tier_pricing"]
    quoted = _d(s["quoted_price_usd"])
    lines = [
        f"# Statement of Work (SOW): {deal.get('project_title', 'Project')}",
        "",
        f"- **Prepared For:** {deal.get('client_name', 'Client')}",
        f"- **Prepared By:** {deal.get('agency_name', 'Agency Partner')}",
        f"- **Timeline:** {deal.get('timeline_weeks', 4)} weeks | **Revision Allowance:** Up to `{deal.get('max_revision_rounds', 2)}` rounds per deliverable",
        "",
        "## 1. Included Deliverables",
        "",
    ]
    for idx, d_item in enumerate(deal.get("deliverables", []), start=1):
        lines.append(f"{idx}. {d_item}")

    lines.extend([
        "",
        "## 2. Investment Options (3-Tier Pricing)",
        "",
        "| Tier | Scope Summary | Investment (USD) |",
        "| :--- | :--- | :---: |",
        f"| **Core** | Core deliverables & standard QA handover | **${t['core_tier_usd']:,.2f}** |",
        f"| **Growth (Recommended)** | Core + analytics setup, team training & 30-day priority support | **${t['growth_recommended_usd']:,.2f}** |",
        f"| **Enterprise Priority** | Accelerated timeline, dedicated Slack channel & 90-day SLA | **${t['enterprise_priority_usd']:,.2f}** |",
        "",
        "## 3. Payment Schedule (Core Engagement)",
        "",
        "| Milestone | Trigger | Share | Amount (USD) |",
        "| :--- | :--- | :---: | :---: |",
    ])
    for m in deal.get("payment_milestones", []):
        pct = _d(m.get("percent", "0"))
        amt = _q2(quoted * pct / Decimal("100"))
        lines.append(f"| {m.get('name', 'Milestone')} | {m.get('trigger', '')} | `{_q2(pct)}%` | `${amt:,.2f}` |")

    lines.extend(["", "## 4. Explicit Out-of-Scope Exclusions", ""])
    for ex in deal.get("out_of_scope_exclusions", []):
        lines.append(f"- {ex}")

    lines.extend([
        "",
        "## 5. Change-Request & Acceptance",
        "",
        "Any feature additions beyond Section 1 or revisions exceeding the agreed cap will be estimated separately via a written Change Order before work begins.",
    ])
    return "\n".join(lines) + "\n"


def build_demo_deal() -> Dict[str, Any]:
    return {
        "agency_name": "Vexora AI Studio",
        "client_name": "Acme Logistics Corp",
        "project_title": "AI Support Triage & Knowledge-Base Automation",
        "timeline_weeks": 4,
        "quoted_price_usd": "12000",
        "direct_expenses_usd": "300",
        "contingency_buffer_pct": "15",
        "max_revision_rounds": 2,
        "team_effort": [
            {"role": "Lead AI Engineer", "hours": "40", "internal_cost_per_hour": "75"},
            {"role": "QA & Solutions Architect", "hours": "20", "internal_cost_per_hour": "60"},
        ],
        "deliverables": [
            "Local RAG knowledge-base ingestion pipeline with evaluation harness",
            "Automated support ticket triage webhook & dashboard",
            "Documentation, self-test suite, and 60-minute team handover workshop",
        ],
        "payment_milestones": [
            {"name": "Kickoff Deposit", "trigger": "Upon SOW signature", "percent": "50"},
            {"name": "Staging Beta", "trigger": "Upon staging demo approval", "percent": "30"},
            {"name": "Final Handover", "trigger": "Upon production sign-off", "percent": "20"},
        ],
        "out_of_scope_exclusions": [
            "Third-party cloud hosting or external LLM API consumption fees",
            "Ongoing 24/7 on-call maintenance beyond the 14-day post-launch warranty",
        ],
    }


def run_self_test() -> int:
    print("[-] Running Agency Proposal, SOW & Margin Calculator Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Profitable 55%+ Margin Deal -> DEAL_APPROVED (100/100)
        good = build_demo_deal()
        d_file = tmp_dir / "deal.json"
        d_file.write_text(json.dumps(good, indent=2), encoding="utf-8")
        ok_rep = analyze_deal(good)
        assert ok_rep["summary"]["verdict"] == "DEAL_APPROVED" and ok_rep["summary"]["deal_score"] == 100
        assert ok_rep["summary"]["gross_margin_pct"] >= 50.0
        print(f"  [1] Profitable Deal Margin Audit: PASS (Score: 100, Margin: {ok_rep['summary']['gross_margin_pct']}%)")

        # Test 2: Underpriced Scope-Creep Trap -> MARGIN_RISK_BLOCKED triggering AGY-001..AGY-005
        bad = {
            "client_name": "Risky Co",
            "project_title": "Cheap Rewrite",
            "quoted_price_usd": "3000",
            "direct_expenses_usd": "200",
            "contingency_buffer_pct": "0",
            "max_revision_rounds": 99,
            "team_effort": [{"role": "Senior Dev", "hours": "40", "internal_cost_per_hour": "65"}],
            "payment_milestones": [{"name": "Kickoff", "trigger": "Sign", "percent": "10"}, {"name": "End", "trigger": "Final", "percent": "80"}],
            "out_of_scope_exclusions": [],
        }
        bad_rep = analyze_deal(bad)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "MARGIN_RISK_BLOCKED"
        assert {"AGY-001", "AGY-002", "AGY-003", "AGY-004", "AGY-005"}.issubset(rules)
        print(f"  [2] Scope-Creep & Margin Gate   : PASS (Score: {bad_rep['summary']['deal_score']}, Rules: {sorted(rules)})")

        # Test 3: 3-Tier Pricing Anchor Ordering (Core < Growth < Enterprise)
        t = ok_rep["three_tier_pricing"]
        assert t["core_tier_usd"] < t["growth_recommended_usd"] < t["enterprise_priority_usd"]
        print(f"  [3] 3-Tier Pricing Generator    : PASS (Core=${t['core_tier_usd']:,.0f}, Growth=${t['growth_recommended_usd']:,.0f}, Ent=${t['enterprise_priority_usd']:,.0f})")

        # Test 4: Client-Ready SOW Markdown Rendering
        sow_md = render_sow_markdown(good, ok_rep)
        assert "Statement of Work (SOW)" in sow_md and "Investment Options (3-Tier Pricing)" in sow_md
        print(f"  [4] Client-Ready SOW.md Export  : PASS ({len(sow_md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(d_file).name == "deal.json"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="agency-sow-margin-calc",
        description="Zero-dependency offline Agency Proposal, SOW, Pricing-Tier & Margin Calculator.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-deal", help="Scaffold a healthy agency deal.json")
    p_init.add_argument("--out", required=True, help="Output JSON path")

    p_an = sub.add_parser("analyze-deal", help="Audit agency deal margin, pricing tiers, and scope-creep risk")
    p_an.add_argument("--deal", required=True, help="Path to deal.json")
    p_an.add_argument("--out", help="Optional JSON report output path")

    p_sow = sub.add_parser("generate-sow", help="Generate a client-ready Statement of Work (SOW.md)")
    p_sow.add_argument("--deal", required=True, help="Path to deal.json")
    p_sow.add_argument("--out", required=True, help="Output SOW.md path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-deal":
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(build_demo_deal(), indent=2), encoding="utf-8")
        print(f"[+] Created demo agency deal: {out_p}")
        return 0

    if args.command == "analyze-deal":
        deal = json.loads(_ensure_safe_file(pathlib.Path(args.deal)).read_text(encoding="utf-8"))
        rep = analyze_deal(deal)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "MARGIN_RISK_BLOCKED" else 1

    if args.command == "generate-sow":
        deal = json.loads(_ensure_safe_file(pathlib.Path(args.deal)).read_text(encoding="utf-8"))
        rep = analyze_deal(deal)
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(render_sow_markdown(deal, rep), encoding="utf-8")
        print(f"[+] Generated client-ready SOW: {out_p}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
