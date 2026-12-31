#!/usr/bin/env python3
"""
Customer Churn-Risk, NPS Sentiment & Win-Back Playbook
Zero-dependency, 100% offline Python 3.10+ Customer Success & Retention engine using exact Decimal math.
Scores account churn risk (0-100), computes portfolio NPS & ARR-at-risk, tags NPS verbatims,
audits 6 retention governance rules (CS-001 to CS-006), and outputs tailored win-back playbooks.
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
from typing import Any, Dict, List, Optional

decimal.getcontext().prec = 28

ZERO = Decimal("0")
TWELVE = Decimal("12")
HUNDRED = Decimal("100")
CENT = Decimal("0.01")

THEME_PATTERNS: Dict[str, tuple[str, ...]] = {
    "pricing_value": (r"expensive", r"price", r"pricing", r"roi", r"cost", r"budget", r"overpriced"),
    "support_sla": (r"support", r"slow response", r"ticket", r"sla", r"unresponsive", r"waiting"),
    "product_bugs": (r"bug", r"crash", r"broken", r"downtime", r"outage", r"error", r"slow"),
    "missing_features": (r"missing", r"feature", r"integration", r"roadmap", r"doesn't support", r"lacks"),
    "onboarding_adoption": (r"confusing", r"hard to use", r"onboarding", r"training", r"adoption", r"setup"),
    "competitor_switch": (r"competitor", r"switching", r"alternative", r"migrating", r"cancel", r"churn"),
}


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


def build_sample_portfolio() -> Dict[str, Any]:
    return {
        "portfolio_name": "Q1 Mid-Market & Enterprise CS Book",
        "accounts": [
            {
                "account_name": "Helios BioLabs",
                "mrr_usd": "4500.00",
                "renewal_in_days": 28,
                "nps_score": 4,
                "nps_comment": "Support tickets take too long and recent product bugs slowed down our lab reporting; considering an alternative.",
                "usage_change_30d_pct": "-42.0",
                "active_seat_utilization_pct": "34.0",
                "open_p1_tickets": 2,
                "last_qbr_days_ago": 115,
                "executive_sponsor_departed": True,
                "payment_failed_count": 0,
            },
            {
                "account_name": "Stratos Freight Co",
                "mrr_usd": "2200.00",
                "renewal_in_days": 75,
                "nps_score": 7,
                "nps_comment": "Product is solid but onboarding new dispatchers is still confusing.",
                "usage_change_30d_pct": "-12.0",
                "active_seat_utilization_pct": "62.0",
                "open_p1_tickets": 0,
                "last_qbr_days_ago": 65,
                "executive_sponsor_departed": False,
                "payment_failed_count": 1,
            },
            {
                "account_name": "Cobalt Analytics",
                "mrr_usd": "3800.00",
                "renewal_in_days": 140,
                "nps_score": 10,
                "nps_comment": "Huge ROI for our team — we want to add 30 more seats next quarter!",
                "usage_change_30d_pct": "18.5",
                "active_seat_utilization_pct": "94.0",
                "open_p1_tickets": 0,
                "last_qbr_days_ago": 30,
                "executive_sponsor_departed": False,
                "payment_failed_count": 0,
            },
        ],
    }


def _tag_comment(comment: str) -> List[str]:
    tl = comment.lower()
    tags = [theme for theme, pats in THEME_PATTERNS.items() if any(re.search(p, tl) for p in pats)]
    return tags


def score_customer(acct: Dict[str, Any]) -> Dict[str, Any]:
    name = str(acct.get("account_name", "Unnamed Account")).strip()
    mrr = q2(to_dec(acct.get("mrr_usd", "0")))
    arr = q2(mrr * TWELVE)
    renewal_days = int(acct.get("renewal_in_days") if acct.get("renewal_in_days") is not None else 365)
    nps = int(acct.get("nps_score") if acct.get("nps_score") is not None else 8)
    comment = str(acct.get("nps_comment", "")).strip()
    usage_delta = to_dec(acct.get("usage_change_30d_pct", "0"))
    seat_util = to_dec(acct.get("active_seat_utilization_pct", "80"))
    p1_tickets = int(acct.get("open_p1_tickets") or 0)
    qbr_days = int(acct.get("last_qbr_days_ago") or 0)
    sponsor_left = bool(acct.get("executive_sponsor_departed", False))
    failed_pmts = int(acct.get("payment_failed_count") or 0)

    if nps >= 9:
        nps_bucket = "Promoter"
    elif nps >= 7:
        nps_bucket = "Passive"
    else:
        nps_bucket = "Detractor"

    themes = _tag_comment(comment)

    # Churn Risk Score (0-100, higher = greater churn risk)
    risk = 0
    if nps <= 6:
        risk += 25
    elif nps <= 8:
        risk += 10

    if usage_delta <= Decimal("-30"):
        risk += 25
    elif usage_delta <= Decimal("-10"):
        risk += 12

    if seat_util < Decimal("40"):
        risk += 15
    elif seat_util < Decimal("65"):
        risk += 8

    if sponsor_left:
        risk += 15
    if p1_tickets >= 2:
        risk += 15
    elif p1_tickets == 1:
        risk += 7
    if failed_pmts >= 1:
        risk += 10
    if renewal_days <= 45 and risk >= 30:
        risk += 10

    risk = min(100, risk)

    if risk >= 60:
        health_tier = "CRITICAL (Red / Exec Save)"
        playbook = [
            f"Launch 48-hour Executive Save Plan for {name} (${arr} ARR, renewal in {renewal_days}d).",
            "Assign VP CS + Engineering Lead to resolve open blockers and present a 30-day recovery milestone plan.",
            "Offer temporary bridge/success-credits tied to adoption KPIs instead of unconditioned discounting.",
        ]
    elif risk >= 30:
        health_tier = "ELEVATED (Amber / CSM Intervention)"
        playbook = [
            f"Schedule proactive Value-Realization Workshop with {name} within 7 days.",
            "Deliver targeted enablement on under-adopted workflows to lift seat utilization above 75%.",
            "Resolve any billing/support friction and lock in executive sponsor alignment ahead of renewal.",
        ]
    else:
        health_tier = "HEALTHY (Green / Expansion Ready)"
        if nps >= 9 and seat_util >= Decimal("80"):
            playbook = [
                f"Flag {name} as Expansion Candidate (NPS {nps}, {q2(seat_util)}% seat utilization).",
                "Propose multi-year seat expansion or add-on tier during upcoming QBR and request G2/case-study quote.",
            ]
        else:
            playbook = [
                f"Maintain standard quarterly business review cadence with {name}.",
                "Monitor 30-day usage trends and share new feature release highlights.",
            ]

    return {
        "account_name": name,
        "mrr_usd": str(mrr),
        "arr_usd": str(arr),
        "renewal_in_days": renewal_days,
        "nps_score": nps,
        "nps_bucket": nps_bucket,
        "nps_themes": themes,
        "usage_change_30d_pct": str(q2(usage_delta)),
        "active_seat_utilization_pct": str(q2(seat_util)),
        "open_p1_tickets": p1_tickets,
        "last_qbr_days_ago": qbr_days,
        "executive_sponsor_departed": sponsor_left,
        "payment_failed_count": failed_pmts,
        "churn_risk_score": risk,
        "health_tier": health_tier,
        "win_back_playbook": playbook,
    }


def analyze_portfolio(data: Dict[str, Any]) -> Dict[str, Any]:
    portfolio_name = str(data.get("portfolio_name", "Unnamed Customer Portfolio"))
    accounts_raw: List[Dict[str, Any]] = data.get("accounts", [])

    scored = [score_customer(a) for a in accounts_raw]
    scored.sort(key=lambda x: (x["churn_risk_score"], to_dec(x["arr_usd"])), reverse=True)

    total_accts = len(scored)
    promoters = sum(1 for a in scored if a["nps_bucket"] == "Promoter")
    passives = sum(1 for a in scored if a["nps_bucket"] == "Passive")
    detractors = sum(1 for a in scored if a["nps_bucket"] == "Detractor")

    if total_accts > 0:
        nps_index = q2(((Decimal(promoters) - Decimal(detractors)) / Decimal(total_accts)) * HUNDRED)
    else:
        nps_index = ZERO

    total_mrr = sum((to_dec(a["mrr_usd"]) for a in scored), ZERO)
    total_arr = sum((to_dec(a["arr_usd"]) for a in scored), ZERO)
    red_arr = sum((to_dec(a["arr_usd"]) for a in scored if a["health_tier"].startswith("CRITICAL")), ZERO)
    amber_arr = sum((to_dec(a["arr_usd"]) for a in scored if a["health_tier"].startswith("ELEVATED")), ZERO)
    green_arr = sum((to_dec(a["arr_usd"]) for a in scored if a["health_tier"].startswith("HEALTHY")), ZERO)

    findings: List[Finding] = []

    # CS-001: Imminent renewal on CRITICAL churn-risk account
    imminent_red = [
        f"{a['account_name']} (${a['arr_usd']} ARR, {a['renewal_in_days']}d)"
        for a in scored
        if a["health_tier"].startswith("CRITICAL") and a["renewal_in_days"] <= 45
    ]
    if imminent_red:
        findings.append(
            Finding(
                rule_id="CS-001",
                severity="CRITICAL",
                penalty=25,
                title="Imminent Renewal Churn Risk (<=45 Days)",
                detail=f"CRITICAL-risk accounts renewing within 45 days: {', '.join(imminent_red)}.",
                recommendation="Trigger immediate Executive Save War-Room with CS, Product, and Account Owner within 48 hours.",
            )
        )

    # CS-002: Severe usage collapse or low seat utilization
    usage_drop = [
        f"{a['account_name']} ({a['usage_change_30d_pct']}% usage, {a['active_seat_utilization_pct']}% seats)"
        for a in scored
        if to_dec(a["usage_change_30d_pct"]) <= Decimal("-30")
        or to_dec(a["active_seat_utilization_pct"]) < Decimal("40")
    ]
    if usage_drop:
        findings.append(
            Finding(
                rule_id="CS-002",
                severity="HIGH",
                penalty=15,
                title="Severe Product Usage Collapse / Shelfware Risk",
                detail=f"Accounts showing >=30% 30-day usage drop or <40% active seats: {', '.join(usage_drop)}.",
                recommendation="Run guided re-onboarding & workflow activation sprint before renewal pricing discussions.",
            )
        )

    # CS-003: Executive sponsor departure
    sponsor_lost = [a["account_name"] for a in scored if a["executive_sponsor_departed"]]
    if sponsor_lost:
        findings.append(
            Finding(
                rule_id="CS-003",
                severity="HIGH",
                penalty=15,
                title="Executive Sponsor Departed (Champion Risk)",
                detail=f"Accounts with departed executive sponsors: {', '.join(sponsor_lost)}.",
                recommendation="Multi-thread into the incoming VP/director immediately with a 1-page realized-ROI summary.",
            )
        )

    # CS-004: Open P1 support escalations
    p1_accts = [f"{a['account_name']} ({a['open_p1_tickets']} P1)" for a in scored if a["open_p1_tickets"] >= 2]
    if p1_accts:
        findings.append(
            Finding(
                rule_id="CS-004",
                severity="MEDIUM",
                penalty=10,
                title="Unresolved P1 Support Escalations",
                detail=f"Accounts carrying >=2 open P1 tickets: {', '.join(p1_accts)}.",
                recommendation="Escalate to Engineering On-Call and deliver daily status updates until P1 queue hits zero.",
            )
        )

    # CS-005: Involuntary churn / failed payments
    billing_risk = [
        f"{a['account_name']} ({a['payment_failed_count']} failed)"
        for a in scored
        if a["payment_failed_count"] >= 1
    ]
    if billing_risk:
        findings.append(
            Finding(
                rule_id="CS-005",
                severity="MEDIUM",
                penalty=10,
                title="Involuntary Churn / Payment Failure Risk",
                detail=f"Accounts with failed billing attempts: {', '.join(billing_risk)}.",
                recommendation="Trigger automated dunning + personal CSM billing outreach to update payment method before suspension.",
            )
        )

    # CS-006: Overdue QBR (>90 days on accounts >= $1,000 MRR)
    overdue_qbr = [
        f"{a['account_name']} ({a['last_qbr_days_ago']}d)"
        for a in scored
        if to_dec(a["mrr_usd"]) >= Decimal("1000") and a["last_qbr_days_ago"] > 90
    ]
    if overdue_qbr:
        findings.append(
            Finding(
                rule_id="CS-006",
                severity="LOW",
                penalty=5,
                title="Overdue Quarterly Business Review (QBR)",
                detail=f"High-value accounts (>=$1,000 MRR) with >90 days since last QBR: {', '.join(overdue_qbr)}.",
                recommendation="Book executive QBRs with ROI scorecards to maintain renewal visibility.",
            )
        )

    retention_score = max(0, 100 - sum(f.penalty for f in findings))
    if retention_score >= 90:
        grade = "A (Strong Net Revenue Retention Posture)"
    elif retention_score >= 75:
        grade = "B (Manageable Watchlist Items)"
    elif retention_score >= 55:
        grade = "C (Elevated Churn Exposure)"
    else:
        grade = "D (Critical ARR-at-Risk Alert)"

    return {
        "portfolio_name": portfolio_name,
        "retention_score": retention_score,
        "grade": grade,
        "summary": {
            "total_accounts": total_accts,
            "portfolio_nps": str(nps_index),
            "promoters": promoters,
            "passives": passives,
            "detractors": detractors,
            "total_mrr_usd": str(q2(total_mrr)),
            "total_arr_usd": str(q2(total_arr)),
            "critical_arr_at_risk_usd": str(q2(red_arr)),
            "elevated_arr_watch_usd": str(q2(amber_arr)),
            "healthy_arr_usd": str(q2(green_arr)),
        },
        "accounts": scored,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines: List[str] = [
        f"# Customer Churn-Risk, NPS Sentiment & Win-Back Report — {report['portfolio_name']}",
        "",
        f"**Retention Health Score:** `{report['retention_score']}/100` — **{report['grade']}** | **Portfolio NPS:** `{s['portfolio_nps']}`",
        "",
        "## 1. Portfolio Retention & ARR Summary",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Total Accounts | {s['total_accounts']} |",
        f"| NPS Split (Promoters / Passives / Detractors) | {s['promoters']} / {s['passives']} / {s['detractors']} |",
        f"| Total MRR | ${s['total_mrr_usd']} |",
        f"| Total ARR | ${s['total_arr_usd']} |",
        f"| Critical Red ARR at Risk | ${s['critical_arr_at_risk_usd']} |",
        f"| Elevated Amber Watch ARR | ${s['elevated_arr_watch_usd']} |",
        f"| Healthy Green ARR | ${s['healthy_arr_usd']} |",
        "",
        "## 2. Ranked Account Churn-Risk Matrix",
        "| Account | ARR ($) | Renewal (d) | NPS | Risk Score | Tier | Themes |",
        "| --- | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for a in report["accounts"]:
        themes_str = ", ".join(a["nps_themes"]) if a["nps_themes"] else "none"
        lines.append(
            f"| {a['account_name']} | ${a['arr_usd']} | {a['renewal_in_days']} | "
            f"{a['nps_score']} ({a['nps_bucket']}) | **{a['churn_risk_score']}** | {a['health_tier']} | {themes_str} |"
        )

    lines.extend(["", "## 3. Tailored Win-Back & Expansion Playbooks"])
    for a in report["accounts"]:
        lines.append(f"### {a['account_name']} — {a['health_tier']} (Risk `{a['churn_risk_score']}/100`)")
        for step in a["win_back_playbook"]:
            lines.append(f"- {step}")

    lines.extend(["", "## 4. Retention Governance Findings (`CS-001` to `CS-006`)"])
    if not report["findings"]:
        lines.append("- **PASS:** Zero retention governance risks detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for Customer Churn-Risk, NPS Sentiment & Win-Back Playbook...")
    passed = 0

    # Test 1: Clean healthy portfolio -> 100/100 retention score, NPS +100.00
    t1 = build_sample_portfolio()
    t1["accounts"] = [t1["accounts"][2]]  # Only Cobalt Analytics
    r1 = analyze_portfolio(t1)
    assert r1["retention_score"] == 100, f"Expected 100, got {r1['retention_score']} ({r1['findings']})"
    assert r1["summary"]["portfolio_nps"] == "100.00"
    assert r1["summary"]["healthy_arr_usd"] == "45600.00"
    passed += 1
    print("  [PASS] Test 1: Healthy Promoter account scores 100/100 with +100.00 NPS & $45,600 ARR")

    # Test 2: Full sample catches all 6 CS rules (CS-001 to CS-006)
    r2 = analyze_portfolio(build_sample_portfolio())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    expected_all = {"CS-001", "CS-002", "CS-003", "CS-004", "CS-005", "CS-006"}
    assert expected_all == rules2, f"Expected {expected_all}, got {rules2}"
    assert r2["summary"]["critical_arr_at_risk_usd"] == "54000.00"
    passed += 1
    print("  [PASS] Test 2: All 6 retention rules (CS-001 to CS-006) & $54,000 Critical ARR-at-Risk verified")

    # Test 3: NPS verbatim sentiment theme tagging
    helios = next(a for a in r2["accounts"] if a["account_name"] == "Helios BioLabs")
    assert {"support_sla", "product_bugs", "competitor_switch"}.issubset(set(helios["nps_themes"]))
    passed += 1
    print("  [PASS] Test 3: NPS verbatim root-cause theme tagging verified")

    # Test 4: Exact Decimal Portfolio NPS calculation (1 Promoter, 1 Passive, 1 Detractor -> 0.00)
    assert r2["summary"]["portfolio_nps"] == "0.00"
    assert r2["summary"]["total_arr_usd"] == "126000.00"
    passed += 1
    print("  [PASS] Test 4: Exact Decimal Portfolio NPS (0.00) & Total ARR ($126,000.00) verified")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "churn_report.md"
        js_p = tmp / "churn_report.json"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        assert md_p.exists() and "Helios BioLabs" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["summary"]["total_accounts"] == 3
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON report exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Customer Churn-Risk, NPS Sentiment & Win-Back Playbook (100% Offline, Exact Decimal Math)"
    )
    parser.add_argument("--input", type=str, help="Path to input customer portfolio JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample customer portfolio JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_portfolio(), indent=2), encoding="utf-8")
        print(f"Sample customer portfolio written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = analyze_portfolio(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"Churn audit complete: {report['portfolio_name']} | Retention Score: {report['retention_score']}/100 | NPS: {report['summary']['portfolio_nps']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
