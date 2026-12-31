#!/usr/bin/env python3
"""
SaaS Multi-Currency Pricing, VAT/GST & PPP Modeler
Zero-dependency, 100% offline Python 3.10+ global SaaS pricing & tax-nexus modeler
using exact Decimal math. Computes PPP-adjusted regional prices, net-of-tax USD realization,
FX buffers, and audits 6 global billing rules (LOC-001 to LOC-006).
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
ONE = Decimal("1")
HUNDRED = Decimal("100")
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


def build_sample_pricing() -> Dict[str, Any]:
    return {
        "product_name": "Vexora Pro Plan (Global SaaS)",
        "base_usd_price": "49.00",
        "fx_buffer_pct": "1.0",
        "tax_inclusive_pricing": True,
        "b2b_vat_reverse_charge_enabled": False,
        "regions": [
            {
                "region_code": "US",
                "currency": "USD",
                "fx_per_usd": "1.00",
                "ppp_index": "1.00",
                "vat_gst_rate_pct": "0.0",
                "target_local_price": "49.00",
                "monthly_active_customers": 400,
                "annual_revenue_usd": "235200.00",
                "economic_nexus_threshold_usd": "100000.00",
            },
            {
                "region_code": "EU",
                "currency": "EUR",
                "fx_per_usd": "0.92",
                "ppp_index": "0.95",
                "vat_gst_rate_pct": "20.0",
                "target_local_price": "45.37",
                "monthly_active_customers": 200,
                "annual_revenue_usd": "115000.00",
                "economic_nexus_threshold_usd": "10000.00",
            },
            {
                "region_code": "IN",
                "currency": "INR",
                "fx_per_usd": "84.00",
                "ppp_index": "0.55",
                "vat_gst_rate_pct": "18.0",
                "target_local_price": "4116.00",
                "monthly_active_customers": 120,
                "annual_revenue_usd": "70560.00",
                "economic_nexus_threshold_usd": "25000.00",
            },
            {
                "region_code": "BR",
                "currency": "BRL",
                "fx_per_usd": "5.50",
                "ppp_index": "0.60",
                "vat_gst_rate_pct": "0.0",
                "target_local_price": "99.00",
                "monthly_active_customers": 80,
                "annual_revenue_usd": "17280.00",
                "economic_nexus_threshold_usd": "15000.00",
            },
        ],
    }


def _is_psychological_price(price: Decimal) -> bool:
    q = q2(price)
    cents = q - q.to_integral_value(rounding=decimal.ROUND_FLOOR)
    if cents in (Decimal("0.00"), Decimal("0.99"), Decimal("0.95"), Decimal("0.90")):
        whole = int(q)
        if whole >= 100 and cents == Decimal("0.00"):
            return (whole % 10 in (0, 9)) or (whole % 5 == 0)
        return True
    return False


def analyze_global_pricing(data: Dict[str, Any]) -> Dict[str, Any]:
    product_name = str(data.get("product_name", "Unnamed SaaS Product"))
    base_usd = max(Decimal("1.00"), q2(to_dec(data.get("base_usd_price", "49.00"))))
    fx_buffer_pct = to_dec(data.get("fx_buffer_pct", "3.0"))
    tax_inclusive = bool(data.get("tax_inclusive_pricing", True))
    reverse_charge = bool(data.get("b2b_vat_reverse_charge_enabled", False))
    regions: List[Dict[str, Any]] = data.get("regions", [])

    nexus_breaches: List[str] = []
    overpriced_ppp: List[str] = []
    arbitrage_risks: List[str] = []
    awkward_prices: List[str] = []
    has_eu_uk_vat = False

    region_rows: List[Dict[str, Any]] = []
    total_gross_mrr_usd = ZERO
    total_net_mrr_usd = ZERO
    total_tax_mrr_usd = ZERO

    for r in regions:
        code = str(r.get("region_code", "XX")).upper().strip()
        ccy = str(r.get("currency", "USD")).upper().strip()
        fx = max(Decimal("0.0001"), to_dec(r.get("fx_per_usd", "1.00")))
        ppp = max(Decimal("0.20"), to_dec(r.get("ppp_index", "1.00")))
        vat_pct = max(ZERO, to_dec(r.get("vat_gst_rate_pct", "0.0")))
        local_price = q2(to_dec(r.get("target_local_price", base_usd * fx)))
        custs = max(0, int(r.get("monthly_active_customers") or 0))
        ann_rev = q2(to_dec(r.get("annual_revenue_usd", "0")))
        nexus_thresh = q2(to_dec(r.get("economic_nexus_threshold_usd", "0")))

        if code in ("EU", "UK", "DE", "FR", "GB") and vat_pct > ZERO:
            has_eu_uk_vat = True

        # Tax calculation
        vat_rate = vat_pct / HUNDRED
        if tax_inclusive and vat_rate > ZERO:
            net_local = q2(local_price / (ONE + vat_rate))
            tax_local = q2(local_price - net_local)
            gross_local = local_price
        else:
            net_local = local_price
            tax_local = q2(local_price * vat_rate)
            gross_local = q2(local_price + tax_local)

        net_usd = q2(net_local / fx)
        gross_usd = q2(gross_local / fx)
        tax_usd = q2(tax_local / fx)

        rec_ppp_local = q2(base_usd * ppp * fx * (ONE + fx_buffer_pct / HUNDRED))
        realization_pct = q2((net_usd / base_usd) * HUNDRED)

        total_gross_mrr_usd += q2(gross_usd * Decimal(custs))
        total_net_mrr_usd += q2(net_usd * Decimal(custs))
        total_tax_mrr_usd += q2(tax_usd * Decimal(custs))

        if nexus_thresh > ZERO and ann_rev >= nexus_thresh and vat_pct == ZERO:
            nexus_breaches.append(f"{code} (${ann_rev} >= ${nexus_thresh} nexus, 0% tax)")
        if ppp < Decimal("0.85") and local_price > (rec_ppp_local * Decimal("1.35")):
            overpriced_ppp.append(f"{code} ({local_price} {ccy} vs ~{rec_ppp_local} PPP fair)")
        if net_usd < (base_usd * Decimal("0.45")):
            arbitrage_risks.append(f"{code} (${net_usd} net = {realization_pct}% of US base)")
        if not _is_psychological_price(local_price):
            awkward_prices.append(f"{code} ({local_price} {ccy})")

        region_rows.append(
            {
                "region_code": code,
                "currency": ccy,
                "local_price": str(local_price),
                "recommended_ppp_local": str(rec_ppp_local),
                "vat_gst_rate_pct": str(q2(vat_pct)),
                "net_usd_per_customer": str(net_usd),
                "realization_vs_base_pct": str(realization_pct),
                "customers": custs,
                "monthly_net_mrr_usd": str(q2(net_usd * Decimal(custs))),
            }
        )

    findings: List[Finding] = []

    if nexus_breaches:
        findings.append(
            Finding(
                rule_id="LOC-001",
                severity="CRITICAL",
                penalty=25,
                title="Economic Nexus / VAT Threshold Breached Without Tax Collection",
                detail=f"Regions exceed statutory tax threshold with 0% tax configured: {', '.join(nexus_breaches)}.",
                recommendation="Register for VAT/GST/Sales Tax (or adopt a Merchant of Record) and enable tax collection immediately.",
            )
        )

    if fx_buffer_pct < Decimal("2.00"):
        findings.append(
            Finding(
                rule_id="LOC-002",
                severity="HIGH",
                penalty=15,
                title="Insufficient FX Volatility Margin Buffer (<2%)",
                detail=f"FX buffer is only {q2(fx_buffer_pct)}% (recommended 3-5% to absorb currency swings and conversion fees).",
                recommendation="Set fx_buffer_pct to 3.0-5.0% and review localized price sheets quarterly.",
            )
        )

    if has_eu_uk_vat and not reverse_charge:
        findings.append(
            Finding(
                rule_id="LOC-003",
                severity="HIGH",
                penalty=15,
                title="Missing B2B VAT Reverse-Charge Validation (EU/UK)",
                detail="Selling into EU/UK VAT jurisdictions without B2B VAT ID validation causes unnecessary tax friction.",
                recommendation="Enable VIES/HMRC VAT ID validation at checkout to apply 0% B2B reverse charge automatically.",
            )
        )

    if overpriced_ppp:
        findings.append(
            Finding(
                rule_id="LOC-004",
                severity="MEDIUM",
                penalty=10,
                title="Unlocalized Emerging-Market Pricing (>1.35x PPP)",
                detail=f"Pricing exceeds local purchasing power by >35%: {', '.join(overpriced_ppp)}.",
                recommendation="Introduce localized PPP pricing tiers to lift emerging-market checkout conversion by 20-40%.",
            )
        )

    if arbitrage_risks:
        findings.append(
            Finding(
                rule_id="LOC-005",
                severity="MEDIUM",
                penalty=10,
                title="Cross-Border VPN Geo-Arbitrage Exposure (<45% Base USD)",
                detail=f"Regional net USD prices fall below 45% of US base price: {', '.join(arbitrage_risks)}.",
                recommendation="Set a 50% global PPP price floor and enforce card-BIN country matching at checkout.",
            )
        )

    if awkward_prices:
        findings.append(
            Finding(
                rule_id="LOC-006",
                severity="LOW",
                penalty=5,
                title="Non-Psychological Odd Local Price Endings",
                detail=f"Raw FX-converted local prices hurt conversion trust: {', '.join(awkward_prices)}.",
                recommendation="Round localized prices to clean psychological endings (e.g., €45, £39, ₹2,499).",
            )
        )

    score = max(0, 100 - sum(f.penalty for f in findings))
    if score >= 90:
        grade = "A (Optimized Global SaaS Localization)"
    elif score >= 75:
        grade = "B (Solid Localization — Minor Polish Needed)"
    elif score >= 55:
        grade = "C (Tax & PPP Conversion Gaps)"
    else:
        grade = "D (Critical Tax Nexus & Margin Erosion Risk)"

    return {
        "product_name": product_name,
        "base_usd_price": str(base_usd),
        "readiness_score": score,
        "grade": grade,
        "summary": {
            "regions_modeled": len(region_rows),
            "monthly_gross_mrr_usd": str(q2(total_gross_mrr_usd)),
            "monthly_tax_liability_usd": str(q2(total_tax_mrr_usd)),
            "monthly_net_mrr_usd": str(q2(total_net_mrr_usd)),
            "annual_net_arr_usd": str(q2(total_net_mrr_usd * Decimal("12"))),
        },
        "regions": region_rows,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines: List[str] = [
        f"# SaaS Multi-Currency Pricing, VAT/GST & PPP Model — {report['product_name']}",
        "",
        f"**Base Price:** `${report['base_usd_price']}` | **Global Pricing Score:** `{report['readiness_score']}/100` — **{report['grade']}**",
        "",
        "## 1. Global Revenue & Tax Summary",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Regions Modeled | {s['regions_modeled']} |",
        f"| Monthly Gross MRR | ${s['monthly_gross_mrr_usd']} |",
        f"| Monthly VAT/GST Tax Liability | ${s['monthly_tax_liability_usd']} |",
        f"| Monthly Net-of-Tax MRR | **${s['monthly_net_mrr_usd']}** |",
        f"| Annualized Net ARR | **${s['annual_net_arr_usd']}** |",
        "",
        "## 2. Regional Localization Matrix",
        "| Region | Ccy | Local Price | Rec. PPP Price | VAT/GST | Net USD/Cust | % of Base | Customers | Net MRR ($) |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in report["regions"]:
        lines.append(
            f"| `{r['region_code']}` | {r['currency']} | {r['local_price']} | {r['recommended_ppp_local']} | "
            f"{r['vat_gst_rate_pct']}% | ${r['net_usd_per_customer']} | {r['realization_vs_base_pct']}% | "
            f"{r['customers']} | ${r['monthly_net_mrr_usd']} |"
        )

    lines.extend(["", "## 3. Global Billing & Tax Findings (`LOC-001` to `LOC-006`)"])
    if not report["findings"]:
        lines.append("- **PASS:** Zero global pricing, tax-nexus, or FX margin issues detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for SaaS Multi-Currency Pricing, VAT/GST & PPP Modeler...")
    passed = 0

    # Test 1: Clean localized pricing with nexus compliance & 3% FX buffer -> 100/100
    t1 = {
        "product_name": "Clean Global SaaS",
        "base_usd_price": "49.00",
        "fx_buffer_pct": "3.0",
        "tax_inclusive_pricing": True,
        "b2b_vat_reverse_charge_enabled": True,
        "regions": [
            {"region_code": "US", "currency": "USD", "fx_per_usd": "1.00", "ppp_index": "1.00", "vat_gst_rate_pct": "8.0", "target_local_price": "49.00", "monthly_active_customers": 100, "annual_revenue_usd": "58800.00", "economic_nexus_threshold_usd": "100000.00"},
            {"region_code": "EU", "currency": "EUR", "fx_per_usd": "0.92", "ppp_index": "0.95", "vat_gst_rate_pct": "20.0", "target_local_price": "49.00", "monthly_active_customers": 50, "annual_revenue_usd": "30000.00", "economic_nexus_threshold_usd": "10000.00"},
            {"region_code": "IN", "currency": "INR", "fx_per_usd": "84.00", "ppp_index": "0.60", "vat_gst_rate_pct": "18.0", "target_local_price": "2499.00", "monthly_active_customers": 50, "annual_revenue_usd": "18000.00", "economic_nexus_threshold_usd": "25000.00"},
        ],
    }
    r1 = analyze_global_pricing(t1)
    assert r1["readiness_score"] == 100, f"Expected 100, got {r1['readiness_score']} ({r1['findings']})"
    passed += 1
    print("  [PASS] Test 1: Compliant multi-currency PPP pricing scores 100/100")

    # Test 2: Sample triggers all 6 localization & tax rules (LOC-001 to LOC-006)
    r2 = analyze_global_pricing(build_sample_pricing())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    expected_all = {"LOC-001", "LOC-002", "LOC-003", "LOC-004", "LOC-005", "LOC-006"}
    assert expected_all == rules2, f"Expected {expected_all}, got {rules2}"
    assert r2["readiness_score"] == 20
    passed += 1
    print("  [PASS] Test 2: All 6 global billing & tax rules (LOC-001 to LOC-006) detected accurately")

    # Test 3: Exact Decimal VAT-inclusive net revenue math check (EUR 45.37 / 1.20 = 37.81 EUR / 0.92 = $41.10)
    eu_row = next(r for r in r2["regions"] if r["region_code"] == "EU")
    assert eu_row["net_usd_per_customer"] == "41.10"
    passed += 1
    print("  [PASS] Test 3: Exact Decimal VAT-inclusive net USD realization ($41.10/cust) verified")

    # Test 4: Tax-exclusive mode adds VAT on top of local price cleanly
    t4 = build_sample_pricing()
    t4["tax_inclusive_pricing"] = False
    r4 = analyze_global_pricing(t4)
    assert Decimal(r4["summary"]["monthly_gross_mrr_usd"]) > Decimal(r4["summary"]["monthly_net_mrr_usd"])
    passed += 1
    print("  [PASS] Test 4: Tax-exclusive gross vs net MRR reconciliation verified")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "global_pricing_report.md"
        js_p = tmp / "global_pricing_report.json"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        assert md_p.exists() and "Regional Localization Matrix" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["readiness_score"] == 20
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON global pricing reports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="SaaS Multi-Currency Pricing, VAT/GST & PPP Modeler (100% Offline, Exact Decimal Math)"
    )
    parser.add_argument("--input", type=str, help="Path to input global pricing config JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample global pricing config JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_pricing(), indent=2), encoding="utf-8")
        print(f"Sample global pricing config written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = analyze_global_pricing(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"Global pricing model complete: {report['product_name']} | Score: {report['readiness_score']}/100 | Net MRR: ${report['summary']['monthly_net_mrr_usd']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
