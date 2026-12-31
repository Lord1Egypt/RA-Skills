#!/usr/bin/env python3
"""
Stripe Subscription, Proration & Dunning-Recovery Simulator
Zero-dependency, 100% offline Python 3.10+ SaaS billing and involuntary-churn recovery simulator
using exact Decimal math. Calculates mid-cycle prorations, Stripe fees, dunning ARR lift,
and audits billing configurations against 6 deterministic rules (BILL-001 to BILL-006).
"""

from __future__ import annotations

import argparse
import dataclasses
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
TWELVE = Decimal("12")
CENT = Decimal("0.01")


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


def build_sample_billing() -> Dict[str, Any]:
    return {
        "product_name": "Vexora Cloud B2B SaaS",
        "active_mrr_usd": "100000.00",
        "active_subscribers": 800,
        "payment_failure_rate_pct": "7.50",
        "stripe_fee_pct": "2.90",
        "stripe_fixed_fee_usd": "0.30",
        "webhook_idempotency_enabled": True,
        "smart_retries_enabled": False,
        "max_retry_attempts": 2,
        "dunning_window_days": 5,
        "card_account_updater_enabled": False,
        "pre_expiry_card_reminder_enabled": False,
        "grace_period_days": 1,
        "proration_scenarios": [
            {
                "customer_id": "cus_upgrade_01",
                "old_plan_usd": "99.00",
                "new_plan_usd": "299.00",
                "billing_cycle_days": 30,
                "days_elapsed": 15,
                "proration_behavior": "create_prorations",
            },
            {
                "customer_id": "cus_downgrade_02",
                "old_plan_usd": "299.00",
                "new_plan_usd": "99.00",
                "billing_cycle_days": 30,
                "days_elapsed": 10,
                "proration_behavior": "create_prorations",
            },
            {
                "customer_id": "cus_leak_03",
                "old_plan_usd": "49.00",
                "new_plan_usd": "199.00",
                "billing_cycle_days": 30,
                "days_elapsed": 6,
                "proration_behavior": "none",
            },
        ],
    }


def simulate_billing(data: Dict[str, Any]) -> Dict[str, Any]:
    product_name = str(data.get("product_name", "Unnamed SaaS Product"))
    active_mrr = q2(to_dec(data.get("active_mrr_usd", "0")))
    active_subs = max(0, int(data.get("active_subscribers") or 0))
    fail_rate_pct = to_dec(data.get("payment_failure_rate_pct", "5.0"))
    fee_pct = to_dec(data.get("stripe_fee_pct", "2.90")) / HUNDRED
    fixed_fee = to_dec(data.get("stripe_fixed_fee_usd", "0.30"))

    idempotent = bool(data.get("webhook_idempotency_enabled", False))
    smart_retries = bool(data.get("smart_retries_enabled", False))
    max_retries = int(data.get("max_retry_attempts") or 0)
    dunning_days = int(data.get("dunning_window_days") or 0)
    card_updater = bool(data.get("card_account_updater_enabled", False))
    pre_expiry = bool(data.get("pre_expiry_card_reminder_enabled", False))
    grace_days = int(data.get("grace_period_days") or 0)

    scenarios_raw: List[Dict[str, Any]] = data.get("proration_scenarios", [])

    # 1. Exact Decimal Proration Calculations
    proration_results: List[Dict[str, Any]] = []
    unbilled_upgrade_leaks: List[str] = []

    for sc in scenarios_raw:
        cid = str(sc.get("customer_id", "cus_unknown"))
        old_p = q2(to_dec(sc.get("old_plan_usd", "0")))
        new_p = q2(to_dec(sc.get("new_plan_usd", "0")))
        cycle_days = max(1, int(sc.get("billing_cycle_days") or 30))
        elapsed = max(0, min(cycle_days, int(sc.get("days_elapsed") or 0)))
        remaining = cycle_days - elapsed
        behavior = str(sc.get("proration_behavior", "create_prorations")).lower().strip()

        rem_fraction = Decimal(remaining) / Decimal(cycle_days)
        if behavior == "none":
            unused_credit = ZERO
            new_charge = ZERO
            net_invoice = ZERO
            if new_p > old_p and remaining > 0:
                leaked = q2((new_p - old_p) * rem_fraction)
                unbilled_upgrade_leaks.append(f"{cid} (${leaked} unbilled)")
        else:
            unused_credit = q2(old_p * rem_fraction)
            new_charge = q2(new_p * rem_fraction)
            net_invoice = q2(new_charge - unused_credit)

        if net_invoice > ZERO:
            stripe_fee = q2((net_invoice * fee_pct) + fixed_fee)
            net_settled = q2(net_invoice - stripe_fee)
        else:
            stripe_fee = ZERO
            net_settled = net_invoice  # negative means customer credit balance

        proration_results.append(
            {
                "customer_id": cid,
                "change_type": "UPGRADE" if new_p > old_p else ("DOWNGRADE" if new_p < old_p else "LATERAL"),
                "old_plan_usd": str(old_p),
                "new_plan_usd": str(new_p),
                "remaining_days": remaining,
                "billing_cycle_days": cycle_days,
                "proration_behavior": behavior,
                "unused_credit_usd": str(unused_credit),
                "new_plan_prorated_usd": str(new_charge),
                "net_invoice_usd": str(net_invoice),
                "stripe_fee_usd": str(stripe_fee),
                "net_cash_settled_usd": str(net_settled),
            }
        )

    # 2. Involuntary Churn & Dunning-Recovery Model
    monthly_failed_mrr = q2(active_mrr * (fail_rate_pct / HUNDRED))

    # Deterministic recovery rate model (baseline 20%, up to 78% with full best practices)
    rec_rate = Decimal("20.00")
    if smart_retries:
        rec_rate += Decimal("25.00")
    if max_retries >= 4:
        rec_rate += Decimal("12.00")
    elif max_retries >= 3:
        rec_rate += Decimal("8.00")
    if card_updater:
        rec_rate += Decimal("13.00")
    if pre_expiry:
        rec_rate += Decimal("8.00")
    rec_rate = min(Decimal("78.00"), rec_rate)

    optimal_rec_rate = Decimal("78.00")
    recovered_mrr = q2(monthly_failed_mrr * (rec_rate / HUNDRED))
    lost_mrr = q2(monthly_failed_mrr - recovered_mrr)
    optimal_recovered_mrr = q2(monthly_failed_mrr * (optimal_rec_rate / HUNDRED))
    incremental_mrr_upside = q2(max(ZERO, optimal_recovered_mrr - recovered_mrr))
    incremental_arr_upside = q2(incremental_mrr_upside * TWELVE)

    # 3. 6 Billing Resilience Rules (BILL-001 to BILL-006)
    findings: List[Finding] = []

    if not idempotent:
        findings.append(
            Finding(
                rule_id="BILL-001",
                severity="CRITICAL",
                penalty=25,
                title="Missing Stripe Webhook Idempotency Protection",
                detail="webhook_idempotency_enabled is False; duplicate webhook deliveries can double-provision seats or corrupt billing state.",
                recommendation="Persist processed Stripe event.id keys in a unique-indexed DB table and enforce idempotency keys on all mutation API calls.",
            )
        )

    retry_gaps: List[str] = []
    if not smart_retries:
        retry_gaps.append("Stripe Smart Retries disabled")
    if max_retries < 3:
        retry_gaps.append(f"only {max_retries} retry attempts (recommended >=4)")
    if dunning_days < 7:
        retry_gaps.append(f"dunning window is only {dunning_days} days (recommended 14-21 days)")
    if retry_gaps:
        findings.append(
            Finding(
                rule_id="BILL-002",
                severity="HIGH",
                penalty=15,
                title="Weak Failed-Payment Retry & Dunning Schedule",
                detail="; ".join(retry_gaps).capitalize() + ".",
                recommendation="Enable ML Smart Retries with 4 attempts spread across 14-21 days to maximize involuntary churn recovery.",
            )
        )

    if fail_rate_pct > Decimal("5.00") and not card_updater:
        findings.append(
            Finding(
                rule_id="BILL-003",
                severity="HIGH",
                penalty=15,
                title="Elevated Payment Failure Rate Without Card Account Updater",
                detail=f"Monthly payment failure rate is {q2(fail_rate_pct)}% (>5% threshold) while Card Account Updater is disabled.",
                recommendation="Enable Stripe Card Account Updater to automatically refresh expired/reissued cards before renewal.",
            )
        )

    if not pre_expiry:
        findings.append(
            Finding(
                rule_id="BILL-004",
                severity="MEDIUM",
                penalty=10,
                title="Missing Pre-Expiry Card Reminder Emails",
                detail="Customers are not notified 14-30 days prior to card expiration.",
                recommendation="Enable pre-dunning reminders with a 1-click hosted Stripe Billing Portal update link.",
            )
        )

    if grace_days < 3:
        findings.append(
            Finding(
                rule_id="BILL-005",
                severity="MEDIUM",
                penalty=10,
                title="Insufficient Past-Due Grace Period (<3 Days)",
                detail=f"Grace period is only {grace_days} day(s); soft declines immediately disrupt paying customers.",
                recommendation="Configure a 7-14 day past_due grace period with in-app billing banners before revoking service access.",
            )
        )

    if unbilled_upgrade_leaks:
        findings.append(
            Finding(
                rule_id="BILL-006",
                severity="LOW",
                penalty=5,
                title="Mid-Cycle Upgrade Proration Revenue Leakage",
                detail=f"Upgrade scenarios use proration_behavior='none': {', '.join(unbilled_upgrade_leaks)}.",
                recommendation="Use proration_behavior='always_invoice' or 'create_prorations' on mid-cycle upgrades to capture immediate expansion MRR.",
            )
        )

    resilience_score = max(0, 100 - sum(f.penalty for f in findings))
    if resilience_score >= 90:
        grade = "A (Enterprise Billing & Dunning Resilience)"
    elif resilience_score >= 75:
        grade = "B (Solid Billing — Minor Recovery Upside)"
    elif resilience_score >= 55:
        grade = "C (Material Involuntary Churn Leakage)"
    else:
        grade = "D (Critical Billing Reliability & Revenue Risk)"

    return {
        "product_name": product_name,
        "resilience_score": resilience_score,
        "grade": grade,
        "dunning_summary": {
            "active_mrr_usd": str(active_mrr),
            "active_subscribers": active_subs,
            "payment_failure_rate_pct": str(q2(fail_rate_pct)),
            "monthly_failed_mrr_usd": str(monthly_failed_mrr),
            "current_recovery_rate_pct": str(rec_rate),
            "monthly_recovered_mrr_usd": str(recovered_mrr),
            "monthly_lost_involuntary_mrr_usd": str(lost_mrr),
            "optimal_recovery_rate_pct": str(optimal_rec_rate),
            "incremental_monthly_mrr_upside_usd": str(incremental_mrr_upside),
            "incremental_annual_arr_upside_usd": str(incremental_arr_upside),
        },
        "proration_results": proration_results,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    d = report["dunning_summary"]
    lines: List[str] = [
        f"# Stripe Subscription, Proration & Dunning-Recovery Report — {report['product_name']}",
        "",
        f"**Billing Resilience Score:** `{report['resilience_score']}/100` — **{report['grade']}**",
        "",
        "## 1. Involuntary Churn & Dunning-Recovery Forecast",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Active MRR / Subscribers | ${d['active_mrr_usd']} ({d['active_subscribers']} subs) |",
        f"| Payment Failure Rate | {d['payment_failure_rate_pct']}% |",
        f"| Monthly Failed MRR | ${d['monthly_failed_mrr_usd']} |",
        f"| Current Recovery Rate | {d['current_recovery_rate_pct']}% (${d['monthly_recovered_mrr_usd']}/mo recovered) |",
        f"| Monthly Lost Involuntary MRR | ${d['monthly_lost_involuntary_mrr_usd']} |",
        f"| Target Best-Practice Recovery Rate | {d['optimal_recovery_rate_pct']}% |",
        f"| **Incremental Monthly MRR Upside** | **+${d['incremental_monthly_mrr_upside_usd']}** |",
        f"| **Incremental Annual ARR Upside** | **+${d['incremental_annual_arr_upside_usd']}** |",
        "",
        "## 2. Mid-Cycle Proration Simulation",
        "| Customer | Type | Plan Change | Rem. Days | Unused Credit | New Charge | Net Invoice | Stripe Fee | Net Settled |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for p in report["proration_results"]:
        lines.append(
            f"| `{p['customer_id']}` | {p['change_type']} | ${p['old_plan_usd']} -> ${p['new_plan_usd']} | "
            f"{p['remaining_days']}/{p['billing_cycle_days']} | -${p['unused_credit_usd']} | "
            f"${p['new_plan_prorated_usd']} | **${p['net_invoice_usd']}** | ${p['stripe_fee_usd']} | ${p['net_cash_settled_usd']} |"
        )

    lines.extend(["", "## 3. Billing Governance Findings (`BILL-001` to `BILL-006`)"])
    if not report["findings"]:
        lines.append("- **PASS:** Zero billing resilience or dunning governance issues detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for Stripe Subscription, Proration & Dunning-Recovery Simulator...")
    passed = 0

    # Test 1: Enterprise-hardened billing config -> 100/100 & 78% recovery
    t1 = {
        "product_name": "Hardened SaaS Billing",
        "active_mrr_usd": "50000.00",
        "active_subscribers": 500,
        "payment_failure_rate_pct": "4.00",
        "webhook_idempotency_enabled": True,
        "smart_retries_enabled": True,
        "max_retry_attempts": 4,
        "dunning_window_days": 14,
        "card_account_updater_enabled": True,
        "pre_expiry_card_reminder_enabled": True,
        "grace_period_days": 7,
        "proration_scenarios": [
            {"customer_id": "c1", "old_plan_usd": "100.00", "new_plan_usd": "200.00", "billing_cycle_days": 30, "days_elapsed": 15, "proration_behavior": "always_invoice"}
        ],
    }
    r1 = simulate_billing(t1)
    assert r1["resilience_score"] == 100, f"Expected 100, got {r1['resilience_score']} ({r1['findings']})"
    assert r1["dunning_summary"]["current_recovery_rate_pct"] == "78.00"
    assert r1["proration_results"][0]["net_invoice_usd"] == "50.00"
    passed += 1
    print("  [PASS] Test 1: Hardened billing scores 100/100 with exact $50.00 mid-cycle upgrade proration")

    # Test 2: Sample config triggers BILL-002, BILL-003, BILL-004, BILL-005, BILL-006
    r2 = simulate_billing(build_sample_billing())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    assert {"BILL-002", "BILL-003", "BILL-004", "BILL-005", "BILL-006"} == rules2, f"Got {rules2}"
    passed += 1
    print("  [PASS] Test 2: Weak retries (BILL-002), card updater (BILL-003), reminders (BILL-004), grace (BILL-005), & leak (BILL-006) caught")

    # Test 3: Missing webhook idempotency triggers CRITICAL BILL-001
    t3 = build_sample_billing()
    t3["webhook_idempotency_enabled"] = False
    r3 = simulate_billing(t3)
    assert "BILL-001" in {f["rule_id"] for f in r3["findings"]}
    passed += 1
    print("  [PASS] Test 3: Missing Stripe webhook idempotency (BILL-001) caught")

    # Test 4: Exact Decimal proration & Stripe fee math check
    # Upgrade $99 -> $299 halfway through 30d: credit=$49.50, charge=$149.50, net=$100.00, fee=2.90+0.30=$3.20, settled=$96.80
    up = r2["proration_results"][0]
    assert up["net_invoice_usd"] == "100.00"
    assert up["stripe_fee_usd"] == "3.20"
    assert up["net_cash_settled_usd"] == "96.80"
    passed += 1
    print("  [PASS] Test 4: Exact Decimal proration ($100.00) & Stripe fee ($3.20 -> $96.80 net) verified")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "stripe_billing_audit.md"
        js_p = tmp / "stripe_billing_audit.json"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        assert md_p.exists() and "Vexora Cloud B2B SaaS" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["resilience_score"] == r2["resilience_score"]
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON billing report exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stripe Subscription, Proration & Dunning-Recovery Simulator (100% Offline, Exact Decimal Math)"
    )
    parser.add_argument("--input", type=str, help="Path to input billing config JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample billing config JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_billing(), indent=2), encoding="utf-8")
        print(f"Sample billing config written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = simulate_billing(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"Billing simulation complete: {report['product_name']} | Resilience Score: {report['resilience_score']}/100 | ARR Upside: +${report['dunning_summary']['incremental_annual_arr_upside_usd']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
