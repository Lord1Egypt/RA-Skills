#!/usr/bin/env python3
"""
E-Commerce Funnel, Cart-Recovery & AOV Upsell Auditor
Zero-dependency, 100% offline Python 3.10+ Shopify/DTC CRO & unit-economics engine
using exact Decimal math. Audits stores against 6 CRO rules (ECOM-001 to ECOM-006),
simulates cart-recovery / AOV / mobile revenue lift, and outputs Markdown & JSON reports.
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
CENT = Decimal("0.01")


def to_dec(val: Any, default: str = "0") -> Decimal:
    if val is None or val == "":
        return Decimal(default)
    return Decimal(str(val))


def q2(val: Decimal) -> Decimal:
    return val.quantize(CENT, rounding=ROUND_HALF_UP)


def safe_div(num: Decimal, den: Decimal) -> Decimal:
    return num / den if den > ZERO else ZERO


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str
    penalty: int
    title: str
    detail: str
    recommendation: str


def build_sample_store() -> Dict[str, Any]:
    return {
        "store_name": "Kova Everyday Carry (DTC Shopify)",
        "period_days": 30,
        "sessions": 80000,
        "product_views": 44000,
        "add_to_carts": 6400,
        "checkouts_initiated": 3200,
        "orders_completed": 1600,
        "gross_revenue_usd": "128000.00",
        "cogs_pct": "32.0",
        "ad_spend_usd": "40000.00",
        "mobile_sessions_pct": "74.0",
        "mobile_conversion_rate_pct": "1.60",
        "desktop_conversion_rate_pct": "3.15",
        "free_shipping_threshold_usd": "150.00",
        "has_guest_checkout": True,
        "has_express_pay": False,
        "abandoned_cart_email_count": 1,
        "abandoned_cart_recovery_rate_pct": "4.5",
        "has_post_purchase_upsell": False,
        "upsell_take_rate_pct": "0.0",
        "avg_upsell_value_usd": "24.00",
    }


def analyze_funnel(data: Dict[str, Any]) -> Dict[str, Any]:
    store_name = str(data.get("store_name", "Unnamed E-Commerce Store"))
    period_days = max(1, int(data.get("period_days") or 30))

    sessions = to_dec(data.get("sessions", "0"))
    pdp_views = to_dec(data.get("product_views", "0"))
    atcs = to_dec(data.get("add_to_carts", "0"))
    checkouts = to_dec(data.get("checkouts_initiated", "0"))
    orders = to_dec(data.get("orders_completed", "0"))
    gross_rev = q2(to_dec(data.get("gross_revenue_usd", "0")))
    cogs_pct = to_dec(data.get("cogs_pct", "35.0"))
    ad_spend = q2(to_dec(data.get("ad_spend_usd", "0")))

    mobile_share = to_dec(data.get("mobile_sessions_pct", "65.0"))
    mobile_cvr = to_dec(data.get("mobile_conversion_rate_pct", "0"))
    desktop_cvr = to_dec(data.get("desktop_conversion_rate_pct", "0"))

    free_ship_thresh = q2(to_dec(data.get("free_shipping_threshold_usd", "0")))
    has_guest = bool(data.get("has_guest_checkout", True))
    has_express = bool(data.get("has_express_pay", True))
    cart_emails = int(data.get("abandoned_cart_email_count") or 0)
    cart_rec_pct = to_dec(data.get("abandoned_cart_recovery_rate_pct", "0"))
    has_upsell = bool(data.get("has_post_purchase_upsell", False))
    avg_upsell_val = q2(to_dec(data.get("avg_upsell_value_usd", "25.00")))

    # Funnel conversion rates
    pdp_rate = q2(safe_div(pdp_views, sessions) * HUNDRED)
    atc_rate = q2(safe_div(atcs, sessions) * HUNDRED)
    cart_to_checkout = q2(safe_div(checkouts, atcs) * HUNDRED)
    checkout_completion = q2(safe_div(orders, checkouts) * HUNDRED)
    overall_cvr = q2(safe_div(orders, sessions) * HUNDRED)
    abandoned_carts = max(ZERO, atcs - orders)
    cart_abandon_rate = q2(safe_div(abandoned_carts, atcs) * HUNDRED)

    # Unit economics
    aov = q2(safe_div(gross_rev, orders))
    rps = q2(safe_div(gross_rev, sessions))
    gross_margin_pct = q2(HUNDRED - cogs_pct)
    gross_profit = q2(gross_rev * (gross_margin_pct / HUNDRED))
    contribution_profit = q2(gross_profit - ad_spend)
    blended_roas = q2(safe_div(gross_rev, ad_spend)) if ad_spend > ZERO else ZERO
    cpa = q2(safe_div(ad_spend, orders)) if orders > ZERO else ZERO

    optimal_free_ship = q2(aov * Decimal("1.20")) if aov > ZERO else ZERO

    # Revenue-Lift Simulations (per 30-day normalized month)
    month_scale = Decimal("30") / Decimal(period_days)

    # 1. Cart Recovery Lift (target 12% recovery on abandoned carts)
    target_rec = Decimal("12.0")
    rec_gap_pct = max(ZERO, target_rec - cart_rec_pct)
    monthly_cart_lift = q2(abandoned_carts * (rec_gap_pct / HUNDRED) * aov * month_scale)

    # 2. Post-Purchase Upsell Lift (10% take rate on completed orders if not enabled)
    if not has_upsell and orders > ZERO:
        monthly_upsell_lift = q2(orders * Decimal("0.10") * avg_upsell_val * month_scale)
    else:
        monthly_upsell_lift = ZERO

    # 3. Mobile Gap Lift (closing 50% of mobile-to-desktop CVR gap)
    mobile_sessions = sessions * (mobile_share / HUNDRED)
    if desktop_cvr > mobile_cvr and mobile_sessions > ZERO:
        cvr_gain_pct = (desktop_cvr - mobile_cvr) * Decimal("0.50")
        monthly_mobile_lift = q2(mobile_sessions * (cvr_gain_pct / HUNDRED) * aov * month_scale)
    else:
        monthly_mobile_lift = ZERO

    total_monthly_lift = q2(monthly_cart_lift + monthly_upsell_lift + monthly_mobile_lift)
    total_annual_lift = q2(total_monthly_lift * Decimal("12"))

    # 6 CRO Audit Rules (ECOM-001 to ECOM-006)
    findings: List[Finding] = []

    # ECOM-001: Forced account creation or checkout completion < 40%
    if not has_guest or (checkouts > ZERO and checkout_completion < Decimal("40.00")):
        reasons = []
        if not has_guest:
            reasons.append("guest checkout is disabled (forced account creation)")
        if checkouts > ZERO and checkout_completion < Decimal("40.00"):
            reasons.append(f"checkout completion is only {checkout_completion}% (<40% floor)")
        findings.append(
            Finding(
                rule_id="ECOM-001",
                severity="CRITICAL",
                penalty=25,
                title="Severe Checkout Friction / Forced Account Wall",
                detail=f"Checkout bottleneck detected: {'; '.join(reasons)}.",
                recommendation="Enable frictionless guest checkout, simplify to 1-page checkout, and display shipping costs upfront.",
            )
        )

    # ECOM-002: High cart abandonment + weak recovery flow
    if cart_abandon_rate > Decimal("72.00") and (cart_emails < 3 or cart_rec_pct < Decimal("8.00")):
        findings.append(
            Finding(
                rule_id="ECOM-002",
                severity="HIGH",
                penalty=15,
                title="Underperforming Abandoned-Cart Recovery Sequence",
                detail=(
                    f"Cart abandonment is {cart_abandon_rate}% with only {cart_emails} recovery email(s) "
                    f"and {q2(cart_rec_pct)}% recovery (target >=3 emails, >=12% recovery)."
                ),
                recommendation="Deploy a 3-touch recovery sequence (1h reminder, 24h social proof/FAQ, 48h time-boxed incentive).",
            )
        )

    # ECOM-003: Mobile conversion gap
    if (
        mobile_share >= Decimal("55.00")
        and desktop_cvr > ZERO
        and mobile_cvr < (desktop_cvr * Decimal("0.60"))
    ):
        findings.append(
            Finding(
                rule_id="ECOM-003",
                severity="HIGH",
                penalty=15,
                title="Severe Mobile Conversion Rate Gap",
                detail=(
                    f"Mobile drives {q2(mobile_share)}% of traffic but converts at {q2(mobile_cvr)}% vs "
                    f"{q2(desktop_cvr)}% on desktop (<60% parity)."
                ),
                recommendation="Add sticky mobile Add-to-Cart bar, optimize mobile LCP image payloads, and place express-pay buttons above the fold.",
            )
        )

    # ECOM-004: Missing express checkout
    if not has_express:
        findings.append(
            Finding(
                rule_id="ECOM-004",
                severity="MEDIUM",
                penalty=10,
                title="Missing 1-Click Express Checkout Wallets",
                detail="Apple Pay, Google Pay, and Shop Pay express checkout wallets are not enabled.",
                recommendation="Enable 1-click express wallets in cart drawer and checkout to lift mobile completion by 10-20%.",
            )
        )

    # ECOM-005: Free-shipping threshold misalignment or missing post-purchase upsell
    ship_issues: List[str] = []
    if aov > ZERO and free_ship_thresh > ZERO:
        ratio = free_ship_thresh / aov
        if ratio < Decimal("1.05"):
            ship_issues.append(f"free-shipping threshold (${free_ship_thresh}) is below 1.05x AOV (${aov}), cannibalizing margin")
        elif ratio > Decimal("1.50"):
            ship_issues.append(f"free-shipping threshold (${free_ship_thresh}) exceeds 1.50x AOV (${aov}), too high to incentivize add-ons")
    if not has_upsell:
        ship_issues.append("1-click post-purchase upsell is disabled")

    if ship_issues:
        findings.append(
            Finding(
                rule_id="ECOM-005",
                severity="MEDIUM",
                penalty=10,
                title="Missed AOV Upsell & Free-Shipping Optimization",
                detail="; ".join(ship_issues).capitalize() + ".",
                recommendation=f"Set free-shipping threshold near ${optimal_free_ship} (1.20x AOV) with a cart progress bar and enable 1-click post-purchase upsells.",
            )
        )

    # ECOM-006: Unprofitable paid acquisition
    if ad_spend > ZERO and (blended_roas < Decimal("2.50") or contribution_profit <= ZERO):
        findings.append(
            Finding(
                rule_id="ECOM-006",
                severity="LOW",
                penalty=5,
                title="Thin Paid-Acquisition Efficiency / Low Blended ROAS",
                detail=f"Blended ROAS is {blended_roas}x (target >=2.50x) with net contribution profit of ${contribution_profit}.",
                recommendation="Pause low-converting ad sets and lift AOV + checkout conversion before scaling paid spend.",
            )
        )

    cro_score = max(0, 100 - sum(f.penalty for f in findings))
    if cro_score >= 90:
        grade = "A (High-Converting DTC Funnel)"
    elif cro_score >= 75:
        grade = "B (Solid Store — Clear AOV/Mobile Upside)"
    elif cro_score >= 55:
        grade = "C (Material Funnel Leaks)"
    else:
        grade = "D (Critical Checkout & Recovery Bottlenecks)"

    cart_sequence = [
        {
            "touch": "Email 1 (T+1 Hour)",
            "subject": "Still thinking it over? Your cart is reserved",
            "goal": "Frictionless reminder with direct cart deep-link and 1-click express checkout.",
        },
        {
            "touch": "Email 2 (T+24 Hours)",
            "subject": "Why 4,000+ customers switched (plus free shipping info)",
            "goal": "Overcome trust/fit objections with top 3 customer reviews, guarantee badge, and FAQ.",
        },
        {
            "touch": "Email 3 (T+48 Hours)",
            "subject": f"Final call: unlock ${optimal_free_ship} free shipping or 10% off today",
            "goal": "Time-boxed 24h incentive exclusively for first-time buyers to close hesitant carts.",
        },
    ]

    return {
        "store_name": store_name,
        "period_days": period_days,
        "cro_score": cro_score,
        "grade": grade,
        "funnel_metrics": {
            "sessions": str(int(sessions)),
            "pdp_view_rate_pct": str(pdp_rate),
            "add_to_cart_rate_pct": str(atc_rate),
            "cart_to_checkout_pct": str(cart_to_checkout),
            "checkout_completion_pct": str(checkout_completion),
            "overall_cvr_pct": str(overall_cvr),
            "cart_abandonment_rate_pct": str(cart_abandon_rate),
        },
        "unit_economics": {
            "gross_revenue_usd": str(gross_rev),
            "aov_usd": str(aov),
            "revenue_per_session_usd": str(rps),
            "gross_margin_pct": str(gross_margin_pct),
            "ad_spend_usd": str(ad_spend),
            "blended_roas": str(blended_roas),
            "cpa_usd": str(cpa),
            "contribution_profit_usd": str(contribution_profit),
            "recommended_free_shipping_threshold_usd": str(optimal_free_ship),
        },
        "revenue_lift_simulation": {
            "monthly_cart_recovery_lift_usd": str(monthly_cart_lift),
            "monthly_upsell_lift_usd": str(monthly_upsell_lift),
            "monthly_mobile_fix_lift_usd": str(monthly_mobile_lift),
            "total_monthly_lift_usd": str(total_monthly_lift),
            "total_annual_lift_usd": str(total_annual_lift),
        },
        "cart_recovery_sequence": cart_sequence,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    fm = report["funnel_metrics"]
    ue = report["unit_economics"]
    rl = report["revenue_lift_simulation"]
    lines: List[str] = [
        f"# E-Commerce Funnel, Cart-Recovery & AOV Audit — {report['store_name']}",
        "",
        f"**Period:** `{report['period_days']} days` | **CRO Efficiency Score:** `{report['cro_score']}/100` — **{report['grade']}**",
        "",
        "## 1. Funnel Conversion Metrics",
        "| Stage / Metric | Value |",
        "| --- | ---: |",
        f"| Sessions | {fm['sessions']} |",
        f"| PDP View Rate | {fm['pdp_view_rate_pct']}% |",
        f"| Add-to-Cart (ATC) Rate | {fm['add_to_cart_rate_pct']}% |",
        f"| Cart-to-Checkout Rate | {fm['cart_to_checkout_pct']}% |",
        f"| Checkout Completion Rate | {fm['checkout_completion_pct']}% |",
        f"| Overall Conversion Rate (CVR) | {fm['overall_cvr_pct']}% |",
        f"| Cart Abandonment Rate | {fm['cart_abandonment_rate_pct']}% |",
        "",
        "## 2. Store Unit Economics",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Gross Revenue | ${ue['gross_revenue_usd']} |",
        f"| Average Order Value (AOV) | ${ue['aov_usd']} |",
        f"| Revenue per Session (RPS) | ${ue['revenue_per_session_usd']} |",
        f"| Gross Margin | {ue['gross_margin_pct']}% |",
        f"| Ad Spend / Blended ROAS | ${ue['ad_spend_usd']} ({ue['blended_roas']}x) |",
        f"| Cost per Acquisition (CPA) | ${ue['cpa_usd']} |",
        f"| Net Contribution Profit | ${ue['contribution_profit_usd']} |",
        f"| Optimal Free-Shipping Threshold (1.20x AOV) | ${ue['recommended_free_shipping_threshold_usd']} |",
        "",
        "## 3. Deterministic Revenue-Lift Forecast",
        "| Optimization Lever | Monthly Lift ($) |",
        "| --- | ---: |",
        f"| Abandoned-Cart Recovery (to 12% target) | +${rl['monthly_cart_recovery_lift_usd']} |",
        f"| 1-Click Post-Purchase Upsell (10% take rate) | +${rl['monthly_upsell_lift_usd']} |",
        f"| Mobile Checkout Parity Fix (50% gap closed) | +${rl['monthly_mobile_fix_lift_usd']} |",
        f"| **Total Monthly Incremental Revenue** | **+${rl['total_monthly_lift_usd']}** |",
        f"| **Annualized Revenue Upside** | **+${rl['total_annual_lift_usd']}** |",
        "",
        "## 4. 3-Touch Abandoned-Cart Recovery Blueprint",
    ]
    for step in report["cart_recovery_sequence"]:
        lines.append(f"- **{step['touch']}** — *Subject:* `{step['subject']}` | {step['goal']}")

    lines.extend(["", "## 5. CRO Audit Findings (`ECOM-001` to `ECOM-006`)"])
    if not report["findings"]:
        lines.append("- **PASS:** Zero CRO or unit-economics bottlenecks detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for E-Commerce Funnel, Cart-Recovery & AOV Upsell Auditor...")
    passed = 0

    # Test 1: Clean high-converting store -> 100/100
    t1 = {
        "store_name": "Peak DTC Brand",
        "period_days": 30,
        "sessions": 50000,
        "product_views": 30000,
        "add_to_carts": 5000,
        "checkouts_initiated": 3000,
        "orders_completed": 1800,
        "gross_revenue_usd": "180000.00",
        "cogs_pct": "30.0",
        "ad_spend_usd": "45000.00",
        "mobile_sessions_pct": "70.0",
        "mobile_conversion_rate_pct": "3.20",
        "desktop_conversion_rate_pct": "4.20",
        "free_shipping_threshold_usd": "120.00",
        "has_guest_checkout": True,
        "has_express_pay": True,
        "abandoned_cart_email_count": 3,
        "abandoned_cart_recovery_rate_pct": "14.0",
        "has_post_purchase_upsell": True,
        "upsell_take_rate_pct": "12.0",
        "avg_upsell_value_usd": "25.00",
    }
    r1 = analyze_funnel(t1)
    assert r1["cro_score"] == 100, f"Expected 100, got {r1['cro_score']} ({r1['findings']})"
    assert r1["unit_economics"]["aov_usd"] == "100.00"
    assert r1["unit_economics"]["blended_roas"] == "4.00"
    passed += 1
    print("  [PASS] Test 1: Optimized DTC store scores 100/100 with $100 AOV & 4.00x ROAS")

    # Test 2: Sample store triggers ECOM-002, ECOM-003, ECOM-004, ECOM-005
    r2 = analyze_funnel(build_sample_store())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    assert {"ECOM-002", "ECOM-003", "ECOM-004", "ECOM-005"} == rules2, f"Got {rules2}"
    assert r2["cro_score"] == 50
    passed += 1
    print("  [PASS] Test 2: Cart recovery (ECOM-002), mobile gap (ECOM-003), express pay (ECOM-004), & AOV (ECOM-005) caught")

    # Test 3: Forced account creation (ECOM-001) & low ROAS (ECOM-006)
    t3 = build_sample_store()
    t3["has_guest_checkout"] = False
    t3["ad_spend_usd"] = "90000.00"
    r3 = analyze_funnel(t3)
    rules3 = {f["rule_id"] for f in r3["findings"]}
    assert {"ECOM-001", "ECOM-006"}.issubset(rules3), f"Got {rules3}"
    passed += 1
    print("  [PASS] Test 3: Forced account wall (ECOM-001) & unprofitable ROAS (ECOM-006) caught")

    # Test 4: Exact Decimal Revenue-Lift math check
    # Sample store: abandoned_carts = 4800, rec_gap = 7.5%, AOV = $80 -> cart lift = 4800 * 0.075 * 80 = $28,800.00
    assert r2["revenue_lift_simulation"]["monthly_cart_recovery_lift_usd"] == "28800.00"
    # Upsell lift = 1600 * 0.10 * 24 = $3,840.00
    assert r2["revenue_lift_simulation"]["monthly_upsell_lift_usd"] == "3840.00"
    passed += 1
    print("  [PASS] Test 4: Exact Decimal cart-recovery ($28,800/mo) & upsell ($3,840/mo) lift verified")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "ecom_audit.md"
        js_p = tmp / "ecom_audit.json"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        assert md_p.exists() and "Kova Everyday Carry" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["cro_score"] == 50
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON report exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="E-Commerce Funnel, Cart-Recovery & AOV Upsell Auditor (100% Offline, Exact Decimal Math)"
    )
    parser.add_argument("--input", type=str, help="Path to input store funnel JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample store funnel JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_store(), indent=2), encoding="utf-8")
        print(f"Sample store funnel written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = analyze_funnel(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"E-commerce audit complete: {report['store_name']} | CRO Score: {report['cro_score']}/100 | Monthly Lift: +${report['revenue_lift_simulation']['total_monthly_lift_usd']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
