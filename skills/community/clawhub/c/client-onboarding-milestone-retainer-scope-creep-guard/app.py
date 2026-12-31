#!/usr/bin/env python3
"""
Client Onboarding, Milestone & Retainer Scope-Creep Guard
Zero-dependency, 100% offline Python 3.10+ agency delivery & retainer governance engine
using exact Decimal math. Tracks retainer burn, effective hourly rate, gross margin,
audits 6 delivery rules (ONB-001 to ONB-006), and drafts Change Orders for scope creep.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime
import decimal
from decimal import Decimal, ROUND_HALF_UP
import json
import pathlib
import sys
import tempfile
from typing import Any, Dict, List, Optional

decimal.getcontext().prec = 28

ZERO = Decimal("0")
HUNDRED = Decimal("100")
CENT = Decimal("0.01")


def to_dec(val: Any, default: str = "0") -> Decimal:
    if val is None or val == "":
        return Decimal(default)
    return Decimal(str(val))


def q2(val: Decimal) -> Decimal:
    return val.quantize(CENT, rounding=ROUND_HALF_UP)


def safe_div(num: Decimal, den: Decimal) -> Decimal:
    return num / den if den > ZERO else ZERO


def parse_date(val: str) -> datetime.date:
    return datetime.date.fromisoformat(val.strip())


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str
    penalty: int
    title: str
    detail: str
    recommendation: str


def build_sample_engagement() -> Dict[str, Any]:
    return {
        "client_name": "Vanguard HealthTech",
        "project_name": "Q1 Growth & CRO Retainer",
        "as_of_date": "2026-12-30",
        "monthly_retainer_usd": "12000.00",
        "included_hours": "60.0",
        "blended_cost_per_hour_usd": "75.00",
        "overage_bill_rate_usd": "225.00",
        "sow_signed": True,
        "kickoff_deposit_paid": True,
        "onboarding_checklist": [
            {"item": "Kickoff call & KPI alignment", "owner": "Agency PM", "completed": True},
            {"item": "Analytics & CRM access granted", "owner": "Client Ops", "completed": True},
            {"item": "Brand guidelines & design system", "owner": "Client Marketing", "completed": False},
            {"item": "Staging deployment access", "owner": "Client DevOps", "completed": True},
        ],
        "milestones": [
            {"name": "M1: Funnel Audit & Roadmap", "due_date": "2026-12-15", "status": "completed", "client_signoff": True},
            {"name": "M2: Checkout Redesign Launch", "due_date": "2026-12-22", "status": "in_progress", "client_signoff": False},
            {"name": "M3: Q1 Experiment Sprint", "due_date": "2027-01-15", "status": "planned", "client_signoff": False},
        ],
        "time_entries": [
            {"task": "Funnel audit & reporting", "hours": "22.0", "in_scope": True, "change_order_approved": False},
            {"task": "Checkout UI implementation", "hours": "34.0", "in_scope": True, "change_order_approved": False},
            {"task": "Unplanned investor pitch deck redesign", "hours": "10.0", "in_scope": False, "change_order_approved": False},
            {"task": "Ad-hoc HubSpot workflow migration", "hours": "6.0", "in_scope": False, "change_order_approved": False},
        ],
    }


def analyze_engagement(data: Dict[str, Any]) -> Dict[str, Any]:
    client_name = str(data.get("client_name", "Unnamed Client"))
    project_name = str(data.get("project_name", "Retainer Engagement"))
    as_of_date = parse_date(str(data.get("as_of_date", datetime.date.today().isoformat())))

    retainer_usd = q2(to_dec(data.get("monthly_retainer_usd", "0")))
    included_hours = to_dec(data.get("included_hours", "0"))
    cost_rate = to_dec(data.get("blended_cost_per_hour_usd", "0"))
    overage_rate = to_dec(data.get("overage_bill_rate_usd", "0"))

    sow_signed = bool(data.get("sow_signed", False))
    deposit_paid = bool(data.get("kickoff_deposit_paid", False))
    checklist: List[Dict[str, Any]] = data.get("onboarding_checklist", [])
    milestones: List[Dict[str, Any]] = data.get("milestones", [])
    time_entries: List[Dict[str, Any]] = data.get("time_entries", [])

    # Onboarding completion
    total_chk = len(checklist)
    done_chk = sum(1 for c in checklist if bool(c.get("completed", False)))
    onboarding_pct = q2(safe_div(Decimal(done_chk), Decimal(total_chk)) * HUNDRED) if total_chk > 0 else HUNDRED
    pending_onboarding = [f"{c.get('item')} ({c.get('owner', 'TBD')})" for c in checklist if not c.get("completed", False)]

    # Milestone tracking
    overdue_milestones: List[str] = []
    unsigned_milestones: List[str] = []
    for m in milestones:
        m_name = str(m.get("name", "Milestone"))
        m_status = str(m.get("status", "planned")).lower().strip()
        m_due = parse_date(str(m.get("due_date", as_of_date.isoformat())))
        m_signed = bool(m.get("client_signoff", False))
        if m_status != "completed" and m_due < as_of_date:
            overdue_milestones.append(f"{m_name} (due {m_due.isoformat()})")
        if m_status == "completed" and not m_signed:
            unsigned_milestones.append(m_name)

    # Time & Scope-Creep Accounting
    in_scope_hrs = ZERO
    approved_oos_hrs = ZERO
    unapproved_oos_hrs = ZERO
    unapproved_oos_items: List[Dict[str, Any]] = []

    for te in time_entries:
        hrs = to_dec(te.get("hours", "0"))
        in_scope = bool(te.get("in_scope", True))
        co_approved = bool(te.get("change_order_approved", False))
        if in_scope:
            in_scope_hrs += hrs
        elif co_approved:
            approved_oos_hrs += hrs
        else:
            unapproved_oos_hrs += hrs
            unapproved_oos_items.append(
                {
                    "task": str(te.get("task", "Out-of-scope task")),
                    "hours": str(q2(hrs)),
                    "billable_value_usd": str(q2(hrs * overage_rate)),
                }
            )

    total_hours = q2(in_scope_hrs + approved_oos_hrs + unapproved_oos_hrs)
    billed_revenue = q2(retainer_usd + (approved_oos_hrs * overage_rate))
    unbilled_leakage_usd = q2(unapproved_oos_hrs * overage_rate)
    utilization_pct = q2(safe_div(in_scope_hrs + unapproved_oos_hrs, included_hours) * HUNDRED) if included_hours > ZERO else ZERO
    remaining_hours = q2(max(ZERO, included_hours - (in_scope_hrs + unapproved_oos_hrs)))

    delivery_cost = q2(total_hours * cost_rate)
    gross_profit = q2(billed_revenue - delivery_cost)
    gross_margin_pct = q2(safe_div(gross_profit, billed_revenue) * HUNDRED) if billed_revenue > ZERO else ZERO
    effective_hourly_rate = q2(safe_div(billed_revenue, total_hours)) if total_hours > ZERO else ZERO

    # 6 Delivery Governance Rules (ONB-001 to ONB-006)
    findings: List[Finding] = []

    if not sow_signed or not deposit_paid:
        missing = []
        if not sow_signed:
            missing.append("SOW is unsigned")
        if not deposit_paid:
            missing.append("kickoff deposit has not cleared")
        findings.append(
            Finding(
                rule_id="ONB-001",
                severity="CRITICAL",
                penalty=25,
                title="Work Initiated Without Legal/Payment Gate",
                detail=f"Delivery governance violation: {' and '.join(missing)}.",
                recommendation="Pause billable work immediately until SOW is countersigned and kickoff invoice clears.",
            )
        )

    if unapproved_oos_hrs > ZERO:
        findings.append(
            Finding(
                rule_id="ONB-002",
                severity="HIGH",
                penalty=15,
                title="Unapproved Out-of-Scope Work (Scope-Creep Leakage)",
                detail=(
                    f"{q2(unapproved_oos_hrs)} unapproved out-of-scope hours logged "
                    f"(${unbilled_leakage_usd} unbilled leakage at ${q2(overage_rate)}/hr)."
                ),
                recommendation="Issue the drafted Change Order before delivering additional out-of-scope tasks.",
            )
        )

    if utilization_pct > HUNDRED:
        findings.append(
            Finding(
                rule_id="ONB-003",
                severity="HIGH",
                penalty=15,
                title="Retainer Hour Overburn (>100% Cap)",
                detail=f"Non-CO hours reached {utilization_pct}% of {q2(included_hours)} included retainer hours.",
                recommendation="Trigger 80%/100% burn alert with client stakeholder and roll overflow into next month or a Change Order.",
            )
        )

    if overdue_milestones or unsigned_milestones:
        parts = []
        if overdue_milestones:
            parts.append(f"Overdue: {', '.join(overdue_milestones)}")
        if unsigned_milestones:
            parts.append(f"Missing sign-off: {', '.join(unsigned_milestones)}")
        findings.append(
            Finding(
                rule_id="ONB-004",
                severity="MEDIUM",
                penalty=10,
                title="Milestone Delay or Missing Client Sign-Off",
                detail="; ".join(parts) + ".",
                recommendation="Send formal milestone sign-off request and document any client-caused dependency delays in writing.",
            )
        )

    if onboarding_pct < Decimal("80.00"):
        findings.append(
            Finding(
                rule_id="ONB-005",
                severity="MEDIUM",
                penalty=10,
                title="Incomplete Client Onboarding Prerequisites",
                detail=f"Onboarding checklist is only {onboarding_pct}% complete (pending: {', '.join(pending_onboarding)}).",
                recommendation="Escalate missing client assets/credentials and pause SLA countdown until prerequisites are fulfilled.",
            )
        )

    if billed_revenue > ZERO and gross_margin_pct < Decimal("45.00"):
        findings.append(
            Finding(
                rule_id="ONB-006",
                severity="LOW",
                penalty=5,
                title="Retainer Gross-Margin Compression (<45%)",
                detail=f"Actual gross margin dropped to {gross_margin_pct}% (effective rate ${effective_hourly_rate}/hr vs ${q2(cost_rate)}/hr cost).",
                recommendation="Re-scope recurring deliverables, enforce Change Orders, or renegotiate retainer tier at renewal.",
            )
        )

    governance_score = max(0, 100 - sum(f.penalty for f in findings))
    if governance_score >= 90:
        grade = "A (Profitable & Controlled Delivery)"
    elif governance_score >= 75:
        grade = "B (Minor Delivery Watch Items)"
    elif governance_score >= 55:
        grade = "C (Scope-Creep & Margin Erosion Risk)"
    else:
        grade = "D (Critical Retainer Governance Failure)"

    change_order_draft: Optional[Dict[str, Any]] = None
    if unapproved_oos_hrs > ZERO:
        change_order_draft = {
            "change_order_id": f"CO-{as_of_date.strftime('%Y%m%d')}-01",
            "client_name": client_name,
            "project_name": project_name,
            "total_oos_hours": str(q2(unapproved_oos_hrs)),
            "rate_per_hour_usd": str(q2(overage_rate)),
            "total_co_amount_usd": str(unbilled_leakage_usd),
            "line_items": unapproved_oos_items,
            "approval_note": (
                f"To keep {project_name} milestones on schedule, please approve Change Order "
                f"for {q2(unapproved_oos_hrs)} out-of-scope hours (${unbilled_leakage_usd}) prior to final asset delivery."
            ),
        }

    return {
        "client_name": client_name,
        "project_name": project_name,
        "as_of_date": as_of_date.isoformat(),
        "governance_score": governance_score,
        "grade": grade,
        "financials": {
            "monthly_retainer_usd": str(retainer_usd),
            "billed_revenue_usd": str(billed_revenue),
            "included_hours": str(q2(included_hours)),
            "in_scope_hours": str(q2(in_scope_hrs)),
            "approved_oos_hours": str(q2(approved_oos_hrs)),
            "unapproved_oos_hours": str(q2(unapproved_oos_hrs)),
            "total_hours_logged": str(total_hours),
            "retainer_utilization_pct": str(utilization_pct),
            "remaining_included_hours": str(remaining_hours),
            "unbilled_scope_creep_leakage_usd": str(unbilled_leakage_usd),
            "delivery_cost_usd": str(delivery_cost),
            "gross_profit_usd": str(gross_profit),
            "actual_gross_margin_pct": str(gross_margin_pct),
            "effective_hourly_rate_usd": str(effective_hourly_rate),
        },
        "onboarding": {
            "completion_pct": str(onboarding_pct),
            "completed_items": done_chk,
            "total_items": total_chk,
            "pending_items": pending_onboarding,
        },
        "milestones_summary": {
            "total": len(milestones),
            "overdue": overdue_milestones,
            "unsigned_completed": unsigned_milestones,
        },
        "change_order_draft": change_order_draft,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    fin = report["financials"]
    onb = report["onboarding"]
    lines: List[str] = [
        f"# Client Onboarding, Milestone & Retainer Scope-Creep Report — {report['client_name']}",
        "",
        f"**Project:** {report['project_name']} | **As-Of Date:** `{report['as_of_date']}`",
        f"**Delivery Governance Score:** `{report['governance_score']}/100` — **{report['grade']}**",
        "",
        "## 1. Retainer Burn & Profitability Summary",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Monthly Retainer | ${fin['monthly_retainer_usd']} |",
        f"| Billed Revenue (incl. Approved COs) | ${fin['billed_revenue_usd']} |",
        f"| Included Hours / Total Logged | {fin['included_hours']}h / {fin['total_hours_logged']}h |",
        f"| Retainer Utilization | {fin['retainer_utilization_pct']}% |",
        f"| Unapproved Out-of-Scope Hours | {fin['unapproved_oos_hours']}h |",
        f"| Unbilled Scope-Creep Leakage | ${fin['unbilled_scope_creep_leakage_usd']} |",
        f"| Delivery Cost | ${fin['delivery_cost_usd']} |",
        f"| Gross Profit / Actual Margin | ${fin['gross_profit_usd']} ({fin['actual_gross_margin_pct']}%) |",
        f"| Effective Hourly Realization Rate | ${fin['effective_hourly_rate_usd']}/hr |",
        f"| Onboarding Readiness | {onb['completion_pct']}% ({onb['completed_items']}/{onb['total_items']}) |",
        "",
        "## 2. Auto-Drafted Change Order (CO)",
    ]
    co = report["change_order_draft"]
    if not co:
        lines.append("_No unapproved out-of-scope hours detected; no Change Order required._")
    else:
        lines.extend(
            [
                f"**Change Order ID:** `{co['change_order_id']}` | **Total Hours:** `{co['total_oos_hours']}h` | **Total Amount:** `${co['total_co_amount_usd']}`",
                "",
                "| Out-of-Scope Task | Hours | Billable Amount ($) |",
                "| --- | ---: | ---: |",
            ]
        )
        for item in co["line_items"]:
            lines.append(f"| {item['task']} | {item['hours']}h | ${item['billable_value_usd']} |")
        lines.extend(["", f"> **Client Note:** {co['approval_note']}"])

    lines.extend(["", "## 3. Delivery Governance Findings (`ONB-001` to `ONB-006`)"])
    if not report["findings"]:
        lines.append("- **PASS:** Zero onboarding, milestone, or scope-creep governance issues detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for Client Onboarding, Milestone & Retainer Scope-Creep Guard...")
    passed = 0

    # Test 1: Clean, profitable, on-track engagement -> 100/100
    t1 = {
        "client_name": "Northstar Corp",
        "project_name": "Enterprise Retainer",
        "as_of_date": "2026-12-30",
        "monthly_retainer_usd": "10000.00",
        "included_hours": "50.0",
        "blended_cost_per_hour_usd": "80.00",
        "overage_bill_rate_usd": "200.00",
        "sow_signed": True,
        "kickoff_deposit_paid": True,
        "onboarding_checklist": [
            {"item": "Kickoff", "owner": "PM", "completed": True},
            {"item": "Access", "owner": "Client", "completed": True},
        ],
        "milestones": [
            {"name": "M1", "due_date": "2026-12-20", "status": "completed", "client_signoff": True},
        ],
        "time_entries": [
            {"task": "Core sprint", "hours": "40.0", "in_scope": True, "change_order_approved": False},
        ],
    }
    r1 = analyze_engagement(t1)
    assert r1["governance_score"] == 100, f"Expected 100, got {r1['governance_score']} ({r1['findings']})"
    assert r1["financials"]["actual_gross_margin_pct"] == "68.00"
    assert r1["change_order_draft"] is None
    passed += 1
    print("  [PASS] Test 1: Controlled retainer scores 100/100 with 68.00% gross margin")

    # Test 2: Sample engagement catches ONB-002, ONB-003, ONB-004, ONB-005
    r2 = analyze_engagement(build_sample_engagement())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    assert {"ONB-002", "ONB-003", "ONB-004", "ONB-005"} == rules2, f"Got {rules2}"
    assert r2["financials"]["unbilled_scope_creep_leakage_usd"] == "3600.00"
    assert r2["change_order_draft"]["total_co_amount_usd"] == "3600.00"
    passed += 1
    print("  [PASS] Test 2: Scope creep (ONB-002), overburn (ONB-003), overdue milestone (ONB-004), & CO ($3,600) verified")

    # Test 3: Unsigned SOW / unpaid deposit (ONB-001) & margin compression (ONB-006)
    t3 = build_sample_engagement()
    t3["sow_signed"] = False
    t3["kickoff_deposit_paid"] = False
    t3["blended_cost_per_hour_usd"] = "110.00"
    r3 = analyze_engagement(t3)
    rules3 = {f["rule_id"] for f in r3["findings"]}
    assert {"ONB-001", "ONB-006"}.issubset(rules3), f"Got {rules3}"
    passed += 1
    print("  [PASS] Test 3: Missing SOW/deposit (ONB-001) & margin compression (ONB-006) caught")

    # Test 4: Approved Change Order adds to billed revenue & eliminates leakage
    t4 = build_sample_engagement()
    for te in t4["time_entries"]:
        if not te["in_scope"]:
            te["change_order_approved"] = True
    r4 = analyze_engagement(t4)
    assert r4["financials"]["unbilled_scope_creep_leakage_usd"] == "0.00"
    assert r4["financials"]["billed_revenue_usd"] == "15600.00"
    passed += 1
    print("  [PASS] Test 4: Approved Change Order revenue ($15,600.00) & zero leakage verified")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "retainer_guard_report.md"
        js_p = tmp / "retainer_guard_report.json"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        assert md_p.exists() and "Vanguard HealthTech" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["governance_score"] == r2["governance_score"]
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON report exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Client Onboarding, Milestone & Retainer Scope-Creep Guard (100% Offline, Exact Decimal Math)"
    )
    parser.add_argument("--input", type=str, help="Path to input client engagement JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample client engagement JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_engagement(), indent=2), encoding="utf-8")
        print(f"Sample retainer engagement written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = analyze_engagement(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"Retainer audit complete: {report['client_name']} | Governance Score: {report['governance_score']}/100 | Margin: {report['financials']['actual_gross_margin_pct']}%"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
