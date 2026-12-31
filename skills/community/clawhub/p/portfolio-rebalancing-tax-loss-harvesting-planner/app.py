#!/usr/bin/env python3
"""
Portfolio Rebalancing & Tax-Loss Harvesting Planner
Zero-dependency, 100% offline Python 3.10+ financial modeling engine using exact Decimal math.
Audits portfolios against 6 governance rules (PORT-001 to PORT-006), generates cash-flow-first
rebalancing trade plans, estimates tax-loss harvesting savings, and checks IRS 30-day wash sales.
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
FOUR_DP = Decimal("0.0001")
WASH_SALE_WINDOW_DAYS = 30
LONG_TERM_DAYS = 365
TLH_MIN_LOSS_THRESHOLD = Decimal("500.00")
CONCENTRATION_LIMIT_PCT = Decimal("25.00")
PORTFOLIO_FEE_LIMIT_BPS = Decimal("35.00")
SINGLE_FUND_FEE_LIMIT_BPS = Decimal("60.00")


def to_dec(val: Any, default: str = "0") -> Decimal:
    if val is None or val == "":
        return Decimal(default)
    return Decimal(str(val))


def q2(val: Decimal) -> Decimal:
    return val.quantize(CENT, rounding=ROUND_HALF_UP)


def q4(val: Decimal) -> Decimal:
    return val.quantize(FOUR_DP, rounding=ROUND_HALF_UP)


def parse_date(date_str: str) -> datetime.date:
    return datetime.date.fromisoformat(date_str.strip())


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
        "portfolio_name": "Core Growth Taxable & IRA Portfolio",
        "as_of_date": "2026-12-30",
        "drift_band_pct": "5.0",
        "new_cash_contribution": "5000.00",
        "short_term_tax_rate_pct": "32.0",
        "long_term_tax_rate_pct": "15.0",
        "target_allocation": {
            "US_Equity": "50.0",
            "Intl_Equity": "20.0",
            "Bonds": "20.0",
            "Cash": "10.0",
        },
        "holdings": [
            {
                "ticker": "VTI",
                "asset_class": "US_Equity",
                "shares": "250",
                "price": "280.00",
                "cost_basis_per_share": "220.00",
                "purchase_date": "2024-03-15",
                "account_type": "taxable",
                "expense_ratio_bps": "3",
                "replacement_ticker": "ITOT",
            },
            {
                "ticker": "VXUS",
                "asset_class": "Intl_Equity",
                "shares": "300",
                "price": "58.00",
                "cost_basis_per_share": "66.00",
                "purchase_date": "2026-06-10",
                "account_type": "taxable",
                "expense_ratio_bps": "7",
                "replacement_ticker": "IXUS",
            },
            {
                "ticker": "BND",
                "asset_class": "Bonds",
                "shares": "200",
                "price": "72.00",
                "cost_basis_per_share": "76.00",
                "purchase_date": "2025-01-20",
                "account_type": "ira",
                "expense_ratio_bps": "3",
                "replacement_ticker": "AGG",
            },
            {
                "ticker": "SGOV",
                "asset_class": "Cash",
                "shares": "82",
                "price": "100.00",
                "cost_basis_per_share": "100.00",
                "purchase_date": "2026-01-05",
                "account_type": "taxable",
                "expense_ratio_bps": "9",
                "replacement_ticker": "BIL",
            },
        ],
        "recent_buys": [],
    }


def analyze_portfolio(data: Dict[str, Any]) -> Dict[str, Any]:
    portfolio_name = str(data.get("portfolio_name", "Unnamed Portfolio"))
    as_of_date = parse_date(str(data.get("as_of_date", datetime.date.today().isoformat())))
    drift_band = to_dec(data.get("drift_band_pct", "5.0"))
    new_cash = to_dec(data.get("new_cash_contribution", "0.00"))
    st_rate = to_dec(data.get("short_term_tax_rate_pct", "32.0")) / HUNDRED
    lt_rate = to_dec(data.get("long_term_tax_rate_pct", "15.0")) / HUNDRED

    target_raw: Dict[str, Any] = data.get("target_allocation", {})
    target_alloc: Dict[str, Decimal] = {k: to_dec(v) for k, v in target_raw.items()}
    holdings_raw: List[Dict[str, Any]] = data.get("holdings", [])
    recent_buys_raw: List[Dict[str, Any]] = data.get("recent_buys", [])

    findings: List[Finding] = []

    # Rule PORT-001: Target allocation sum check
    target_sum = sum(target_alloc.values(), ZERO)
    if abs(target_sum - HUNDRED) > Decimal("0.01"):
        findings.append(
            Finding(
                rule_id="PORT-001",
                severity="CRITICAL",
                penalty=25,
                title="Target Allocation Weights Do Not Sum to 100%",
                detail=f"Target allocation sums to {q2(target_sum)}% instead of 100.00%.",
                recommendation="Adjust target_allocation weights so all asset classes sum to exactly 100.00%.",
            )
        )

    # Index recent buys within 30 calendar days for IRS wash-sale rule
    recent_buy_tickers: Dict[str, datetime.date] = {}
    for rb in recent_buys_raw:
        rb_ticker = str(rb.get("ticker", "")).upper().strip()
        rb_date = parse_date(str(rb.get("date", as_of_date.isoformat())))
        delta_days = (as_of_date - rb_date).days
        if 0 <= delta_days <= WASH_SALE_WINDOW_DAYS:
            if rb_ticker not in recent_buy_tickers or rb_date > recent_buy_tickers[rb_ticker]:
                recent_buy_tickers[rb_ticker] = rb_date

    # Process holdings
    enriched_holdings: List[Dict[str, Any]] = []
    class_values: Dict[str, Decimal] = {cls: ZERO for cls in target_alloc}
    total_current_value = ZERO
    total_cost_basis = ZERO
    weighted_fee_num = ZERO

    for h in holdings_raw:
        ticker = str(h.get("ticker", "")).upper().strip()
        asset_class = str(h.get("asset_class", "Other")).strip()
        shares = to_dec(h.get("shares", "0"))
        price = to_dec(h.get("price", "0"))
        cost_per_share = to_dec(h.get("cost_basis_per_share", price))
        purchase_date = parse_date(str(h.get("purchase_date", as_of_date.isoformat())))
        account_type = str(h.get("account_type", "taxable")).lower().strip()
        expense_bps = to_dec(h.get("expense_ratio_bps", "0"))
        replacement = str(h.get("replacement_ticker", "")).upper().strip()

        market_value = q2(shares * price)
        cost_basis = q2(shares * cost_per_share)
        unrealized_gl = q2(market_value - cost_basis)
        days_held = (as_of_date - purchase_date).days
        term = "LONG_TERM" if days_held > LONG_TERM_DAYS else "SHORT_TERM"

        total_current_value += market_value
        total_cost_basis += cost_basis
        weighted_fee_num += market_value * expense_bps
        class_values[asset_class] = class_values.get(asset_class, ZERO) + market_value

        enriched_holdings.append(
            {
                "ticker": ticker,
                "asset_class": asset_class,
                "shares": shares,
                "price": price,
                "cost_basis_per_share": cost_per_share,
                "market_value": market_value,
                "cost_basis": cost_basis,
                "unrealized_gl": unrealized_gl,
                "days_held": days_held,
                "term": term,
                "account_type": account_type,
                "expense_ratio_bps": expense_bps,
                "replacement_ticker": replacement,
            }
        )

    post_cash_total = q2(total_current_value + new_cash)
    weighted_expense_bps = (
        q2(weighted_fee_num / total_current_value) if total_current_value > ZERO else ZERO
    )

    # Rule PORT-004: Single-position concentration risk (>25% non-cash)
    concentrated_positions: List[str] = []
    if total_current_value > ZERO:
        for eh in enriched_holdings:
            weight_pct = q2((eh["market_value"] / total_current_value) * HUNDRED)
            eh["weight_pct"] = weight_pct
            if eh["asset_class"].lower() != "cash" and weight_pct > CONCENTRATION_LIMIT_PCT:
                concentrated_positions.append(f"{eh['ticker']} ({weight_pct}%)")
    else:
        for eh in enriched_holdings:
            eh["weight_pct"] = ZERO

    if concentrated_positions:
        findings.append(
            Finding(
                rule_id="PORT-004",
                severity="MEDIUM",
                penalty=10,
                title="Single-Position Concentration Risk Detected",
                detail=f"Non-cash holdings exceed {CONCENTRATION_LIMIT_PCT}% concentration cap: {', '.join(concentrated_positions)}.",
                recommendation="Trim concentrated positions gradually or direct new contributions to underrepresented asset classes.",
            )
        )

    # Rule PORT-006: High-fee fund drag
    high_fee_funds = [
        f"{eh['ticker']} ({eh['expense_ratio_bps']} bps)"
        for eh in enriched_holdings
        if eh["expense_ratio_bps"] > SINGLE_FUND_FEE_LIMIT_BPS
    ]
    if weighted_expense_bps > PORTFOLIO_FEE_LIMIT_BPS or high_fee_funds:
        detail_parts = [f"Weighted portfolio fee is {weighted_expense_bps} bps (limit {PORTFOLIO_FEE_LIMIT_BPS} bps)."]
        if high_fee_funds:
            detail_parts.append(f"High-fee holdings (>{SINGLE_FUND_FEE_LIMIT_BPS} bps): {', '.join(high_fee_funds)}.")
        findings.append(
            Finding(
                rule_id="PORT-006",
                severity="LOW",
                penalty=5,
                title="High Expense-Ratio Fee Drag",
                detail=" ".join(detail_parts),
                recommendation="Replace high-fee active funds with low-cost index ETFs (3-15 bps) in tax-advantaged accounts or during rebalancing.",
            )
        )

    # Compute allocation table & drift (Rule PORT-002)
    all_classes = sorted(set(target_alloc.keys()) | set(class_values.keys()))
    allocation_rows: List[Dict[str, Any]] = []
    drifted_classes: List[str] = []

    for cls in all_classes:
        curr_val = q2(class_values.get(cls, ZERO))
        curr_pct = (
            q2((curr_val / total_current_value) * HUNDRED) if total_current_value > ZERO else ZERO
        )
        tgt_pct = q2(target_alloc.get(cls, ZERO))
        tgt_val_post_cash = q2(post_cash_total * (tgt_pct / HUNDRED))
        drift_pct = q2(curr_pct - tgt_pct)
        dollar_delta = q2(tgt_val_post_cash - curr_val)  # positive = buy, negative = sell

        is_breach = abs(drift_pct) > drift_band
        if is_breach:
            drifted_classes.append(f"{cls} ({drift_pct:+}% vs ±{drift_band}% band)")

        allocation_rows.append(
            {
                "asset_class": cls,
                "current_value": str(curr_val),
                "current_pct": str(curr_pct),
                "target_pct": str(tgt_pct),
                "drift_pct": str(drift_pct),
                "target_value_post_cash": str(tgt_val_post_cash),
                "rebalance_delta_usd": str(dollar_delta),
                "drift_breach": is_breach,
            }
        )

    if drifted_classes:
        findings.append(
            Finding(
                rule_id="PORT-002",
                severity="HIGH",
                penalty=15,
                title="Asset-Class Allocation Drift Exceeds Tolerance Band",
                detail=f"Asset classes breaching ±{drift_band}% drift band: {', '.join(drifted_classes)}.",
                recommendation="Execute cash-flow-first buys into underweight classes and trim overweight positions in tax-advantaged accounts first.",
            )
        )

    # Tax-Loss Harvesting & Wash-Sale Checks (PORT-003 & PORT-005)
    tlh_opportunities: List[Dict[str, Any]] = []
    wash_sale_violations: List[str] = []
    missing_replacement_losses: List[str] = []
    total_harvestable_st_loss = ZERO
    total_harvestable_lt_loss = ZERO
    total_estimated_tax_savings = ZERO
    clearance_date = (as_of_date + datetime.timedelta(days=WASH_SALE_WINDOW_DAYS + 1)).isoformat()

    for eh in enriched_holdings:
        if eh["account_type"] == "taxable" and eh["unrealized_gl"] <= -TLH_MIN_LOSS_THRESHOLD:
            loss_abs = abs(eh["unrealized_gl"])
            ticker = eh["ticker"]
            replacement = eh["replacement_ticker"]

            has_recent_buy = ticker in recent_buy_tickers
            same_replacement = bool(replacement) and replacement == ticker
            wash_sale_risk = has_recent_buy or same_replacement

            if wash_sale_risk:
                reason = (
                    f"bought within 30 days on {recent_buy_tickers[ticker].isoformat()}"
                    if has_recent_buy
                    else f"replacement_ticker '{replacement}' is identical to '{ticker}'"
                )
                wash_sale_violations.append(f"{ticker} ({reason})")

            if not replacement:
                missing_replacement_losses.append(f"{ticker} (loss ${loss_abs})")

            tax_rate = st_rate if eh["term"] == "SHORT_TERM" else lt_rate
            est_tax_savings = q2(loss_abs * tax_rate)

            if not wash_sale_risk and replacement:
                if eh["term"] == "SHORT_TERM":
                    total_harvestable_st_loss += loss_abs
                else:
                    total_harvestable_lt_loss += loss_abs
                total_estimated_tax_savings += est_tax_savings

            tlh_opportunities.append(
                {
                    "ticker": ticker,
                    "asset_class": eh["asset_class"],
                    "shares": str(eh["shares"]),
                    "market_value": str(eh["market_value"]),
                    "unrealized_loss": str(q2(loss_abs)),
                    "term": eh["term"],
                    "applicable_tax_rate_pct": str(q2(tax_rate * HUNDRED)),
                    "estimated_tax_savings": str(est_tax_savings),
                    "replacement_ticker": replacement or "UNSET",
                    "wash_sale_blocked": wash_sale_risk,
                    "wash_sale_clearance_date": clearance_date,
                }
            )

    if wash_sale_violations:
        findings.append(
            Finding(
                rule_id="PORT-003",
                severity="HIGH",
                penalty=15,
                title="IRS 30-Day Wash-Sale Violation Risk",
                detail=f"Cannot harvest tax losses without triggering wash sale: {', '.join(wash_sale_violations)}.",
                recommendation=f"Defer harvesting until at least {clearance_date} or swap into a non-substantially-identical replacement ETF.",
            )
        )

    if missing_replacement_losses:
        findings.append(
            Finding(
                rule_id="PORT-005",
                severity="MEDIUM",
                penalty=10,
                title="Unharvested Tax-Loss Opportunity Missing Replacement Ticker",
                detail=f"Taxable lots with >=${TLH_MIN_LOSS_THRESHOLD} unrealized loss lack a replacement_ticker: {', '.join(missing_replacement_losses)}.",
                recommendation="Assign a correlated, non-substantially-identical ETF replacement (e.g., VTI -> ITOT, VXUS -> IXUS) to harvest losses while maintaining market exposure.",
            )
        )

    # Generate Cash-Flow-First Rebalancing Trade Plan
    trade_plan: List[Dict[str, Any]] = []
    remaining_cash = new_cash

    # Step 1: Allocate new cash contribution proportionally to underweight classes
    underweight_rows = [
        r for r in allocation_rows if to_dec(r["rebalance_delta_usd"]) > ZERO
    ]
    total_underweight_need = sum(
        (to_dec(r["rebalance_delta_usd"]) for r in underweight_rows), ZERO
    )

    cash_allocated_by_class: Dict[str, Decimal] = {}
    if remaining_cash > ZERO and total_underweight_need > ZERO:
        for r in underweight_rows:
            cls = r["asset_class"]
            need = to_dec(r["rebalance_delta_usd"])
            alloc_share = q2(min(need, remaining_cash * (need / total_underweight_need)))
            if alloc_share > ZERO:
                cash_allocated_by_class[cls] = alloc_share
                trade_plan.append(
                    {
                        "action": "BUY_NEW_CASH",
                        "asset_class": cls,
                        "amount_usd": str(alloc_share),
                        "tax_impact_usd": "0.00",
                        "rationale": f"Deploy new cash contribution into underweight {cls} (zero realized tax).",
                    }
                )

    # Step 2: Remaining sells from overweight classes & buys into still-underweight classes
    for r in allocation_rows:
        cls = r["asset_class"]
        delta = to_dec(r["rebalance_delta_usd"])
        cash_used = cash_allocated_by_class.get(cls, ZERO)
        net_delta = q2(delta - cash_used)

        if net_delta < Decimal("-100.00"):
            sell_amt = abs(net_delta)
            # Estimate tax impact if selling from taxable vs tax-advantaged
            cls_holdings = [eh for eh in enriched_holdings if eh["asset_class"] == cls]
            # Prefer IRA/401k/Roth first for zero tax
            tax_adv_val = sum(
                (eh["market_value"] for eh in cls_holdings if eh["account_type"] != "taxable"),
                ZERO,
            )
            taxable_sell = max(ZERO, sell_amt - tax_adv_val)
            est_tax = ZERO
            if taxable_sell > ZERO:
                taxable_lots = [eh for eh in cls_holdings if eh["account_type"] == "taxable" and eh["market_value"] > ZERO]
                if taxable_lots:
                    # Approximate proportional gain ratio on taxable lots
                    tot_taxable_val = sum((eh["market_value"] for eh in taxable_lots), ZERO)
                    tot_taxable_gain = sum((max(ZERO, eh["unrealized_gl"]) for eh in taxable_lots), ZERO)
                    gain_ratio = tot_taxable_gain / tot_taxable_val if tot_taxable_val > ZERO else ZERO
                    est_tax = q2(taxable_sell * gain_ratio * lt_rate)
            trade_plan.append(
                {
                    "action": "SELL_REBALANCE",
                    "asset_class": cls,
                    "amount_usd": str(q2(sell_amt)),
                    "tax_impact_usd": str(est_tax),
                    "rationale": (
                        f"Trim overweight {cls} (prioritize tax-advantaged accounts; "
                        f"estimated taxable portion ${q2(taxable_sell)})."
                    ),
                }
            )
        elif net_delta > Decimal("100.00"):
            trade_plan.append(
                {
                    "action": "BUY_REBALANCE",
                    "asset_class": cls,
                    "amount_usd": str(q2(net_delta)),
                    "tax_impact_usd": "0.00",
                    "rationale": f"Reinvest rebalance proceeds into underweight {cls}.",
                }
            )

    # Step 3: Add approved TLH swap trades
    for opp in tlh_opportunities:
        if not opp["wash_sale_blocked"] and opp["replacement_ticker"] != "UNSET":
            trade_plan.append(
                {
                    "action": "HARVEST_SWAP",
                    "asset_class": opp["asset_class"],
                    "amount_usd": opp["market_value"],
                    "tax_impact_usd": f"-{opp['estimated_tax_savings']}",
                    "rationale": (
                        f"Sell {opp['ticker']} ({opp['shares']} sh) & immediately buy {opp['replacement_ticker']} "
                        f"to harvest ${opp['unrealized_loss']} {opp['term']} loss "
                        f"(est. tax savings ${opp['estimated_tax_savings']}; avoid {opp['ticker']} until {opp['wash_sale_clearance_date']})."
                    ),
                }
            )

    # Deterministic 0-100 Score
    total_penalty = sum(f.penalty for f in findings)
    score = max(0, 100 - total_penalty)
    if score >= 90:
        grade = "A (Tax-Efficient & Balanced)"
    elif score >= 75:
        grade = "B (Minor Drift / Optimization Available)"
    elif score >= 55:
        grade = "C (Rebalancing & Tax Action Needed)"
    else:
        grade = "D (Critical Allocation / Compliance Risk)"

    return {
        "portfolio_name": portfolio_name,
        "as_of_date": as_of_date.isoformat(),
        "score": score,
        "grade": grade,
        "summary": {
            "total_current_value_usd": str(q2(total_current_value)),
            "new_cash_contribution_usd": str(q2(new_cash)),
            "post_cash_total_usd": str(post_cash_total),
            "total_cost_basis_usd": str(q2(total_cost_basis)),
            "total_unrealized_gl_usd": str(q2(total_current_value - total_cost_basis)),
            "weighted_expense_ratio_bps": str(weighted_expense_bps),
            "drift_band_pct": str(q2(drift_band)),
            "harvestable_short_term_loss_usd": str(q2(total_harvestable_st_loss)),
            "harvestable_long_term_loss_usd": str(q2(total_harvestable_lt_loss)),
            "estimated_tlh_tax_savings_usd": str(q2(total_estimated_tax_savings)),
            "wash_sale_clearance_date": clearance_date,
        },
        "allocation": allocation_rows,
        "tlh_opportunities": tlh_opportunities,
        "trade_plan": trade_plan,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines: List[str] = [
        f"# Portfolio Rebalancing & Tax-Loss Harvesting Plan — {report['portfolio_name']}",
        "",
        f"**As-Of Date:** `{report['as_of_date']}` | **Portfolio Hygiene Score:** `{report['score']}/100` — **{report['grade']}**",
        "",
        "## 1. Executive Summary",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Current Portfolio Value | ${s['total_current_value_usd']} |",
        f"| New Cash Contribution | ${s['new_cash_contribution_usd']} |",
        f"| Post-Cash Total Value | ${s['post_cash_total_usd']} |",
        f"| Total Cost Basis | ${s['total_cost_basis_usd']} |",
        f"| Total Unrealized Gain / Loss | ${s['total_unrealized_gl_usd']} |",
        f"| Weighted Expense Ratio | {s['weighted_expense_ratio_bps']} bps |",
        f"| Harvestable Short-Term Losses | ${s['harvestable_short_term_loss_usd']} |",
        f"| Harvestable Long-Term Losses | ${s['harvestable_long_term_loss_usd']} |",
        f"| Estimated TLH Tax Savings | ${s['estimated_tlh_tax_savings_usd']} |",
        f"| Wash-Sale Clearance Date | `{s['wash_sale_clearance_date']}` |",
        "",
        "## 2. Asset-Class Allocation & Drift",
        "| Asset Class | Current ($) | Current (%) | Target (%) | Drift (%) | Rebalance Delta ($) | Status |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]

    for r in report["allocation"]:
        status = "BREACH" if r["drift_breach"] else "OK"
        lines.append(
            f"| {r['asset_class']} | ${r['current_value']} | {r['current_pct']}% | "
            f"{r['target_pct']}% | {r['drift_pct']}% | ${r['rebalance_delta_usd']} | {status} |"
        )

    lines.extend(["", "## 3. Tax-Loss Harvesting Opportunities"])
    if not report["tlh_opportunities"]:
        lines.append("_No taxable lots meet the >= $500 unrealized loss threshold._")
    else:
        lines.extend(
            [
                "| Ticker | Term | Unrealized Loss | Est. Tax Savings | Replacement | Wash-Sale Status |",
                "| --- | --- | ---: | ---: | --- | --- |",
            ]
        )
        for opp in report["tlh_opportunities"]:
            ws_status = "BLOCKED (30-day rule)" if opp["wash_sale_blocked"] else "CLEAR"
            lines.append(
                f"| {opp['ticker']} | {opp['term']} | ${opp['unrealized_loss']} | "
                f"${opp['estimated_tax_savings']} | {opp['replacement_ticker']} | {ws_status} |"
            )

    lines.extend(["", "## 4. Tax-Aware Execution Trade Plan"])
    if not report["trade_plan"]:
        lines.append("_Portfolio is within drift tolerance; no trades required._")
    else:
        lines.extend(
            [
                "| Action | Asset Class | Amount ($) | Est. Tax Impact ($) | Rationale |",
                "| --- | --- | ---: | ---: | --- |",
            ]
        )
        for t in report["trade_plan"]:
            lines.append(
                f"| `{t['action']}` | {t['asset_class']} | ${t['amount_usd']} | ${t['tax_impact_usd']} | {t['rationale']} |"
            )

    lines.extend(["", "## 5. Governance Audit Findings (`PORT-001` to `PORT-006`)"])
    if not report["findings"]:
        lines.append("- **PASS:** Zero governance or tax-compliance issues detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )

    lines.extend(
        [
            "",
            "---",
            "_Disclaimer: Deterministic financial modeling output for informational and educational planning only; consult a qualified CPA or fiduciary advisor before executing tax trades._",
        ]
    )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for Portfolio Rebalancing & Tax-Loss Harvesting Planner...")
    passed = 0

    # Test 1: Balanced, low-fee, diversified portfolio -> 100/100
    t1_data = {
        "portfolio_name": "Balanced Index Core",
        "as_of_date": "2026-12-30",
        "drift_band_pct": "5.0",
        "new_cash_contribution": "2000.00",
        "target_allocation": {"US_Equity": "50.0", "Intl_Equity": "20.0", "Bonds": "20.0", "Cash": "10.0"},
        "holdings": [
            {"ticker": "VTI", "asset_class": "US_Equity", "shares": "100", "price": "250.00", "cost_basis_per_share": "200.00", "purchase_date": "2024-01-10", "account_type": "taxable", "expense_ratio_bps": "3", "replacement_ticker": "ITOT"},
            {"ticker": "SCHB", "asset_class": "US_Equity", "shares": "500", "price": "50.00", "cost_basis_per_share": "45.00", "purchase_date": "2024-01-10", "account_type": "ira", "expense_ratio_bps": "3", "replacement_ticker": "VTI"},
            {"ticker": "VXUS", "asset_class": "Intl_Equity", "shares": "400", "price": "50.00", "cost_basis_per_share": "48.00", "purchase_date": "2024-01-10", "account_type": "taxable", "expense_ratio_bps": "7", "replacement_ticker": "IXUS"},
            {"ticker": "BND", "asset_class": "Bonds", "shares": "250", "price": "80.00", "cost_basis_per_share": "79.00", "purchase_date": "2024-01-10", "account_type": "ira", "expense_ratio_bps": "3", "replacement_ticker": "AGG"},
            {"ticker": "SGOV", "asset_class": "Cash", "shares": "100", "price": "100.00", "cost_basis_per_share": "100.00", "purchase_date": "2026-01-10", "account_type": "taxable", "expense_ratio_bps": "9", "replacement_ticker": "BIL"},
        ],
    }
    r1 = analyze_portfolio(t1_data)
    assert r1["score"] == 100, f"Expected 100, got {r1['score']} ({r1['findings']})"
    assert r1["summary"]["total_current_value_usd"] == "100000.00"
    assert any(t["action"] == "BUY_NEW_CASH" for t in r1["trade_plan"])
    passed += 1
    print("  [PASS] Test 1: Clean balanced portfolio scores 100/100 with cash-flow-first buys")

    # Test 2: Drift breach (PORT-002) + Single-position concentration (PORT-004)
    t2_data = build_sample_portfolio()
    r2 = analyze_portfolio(t2_data)
    rule_ids_2 = {f["rule_id"] for f in r2["findings"]}
    assert "PORT-002" in rule_ids_2, f"Expected PORT-002, got {rule_ids_2}"
    assert "PORT-004" in rule_ids_2, f"Expected PORT-004, got {rule_ids_2}"
    assert r2["score"] == 75, f"Expected 75, got {r2['score']}"
    passed += 1
    print("  [PASS] Test 2: Allocation drift (PORT-002) & concentration (PORT-004) detected")

    # Test 3: Exact Decimal Tax-Loss Harvesting (VXUS loss = $2,400 ST @ 32% = $768.00 tax savings)
    assert r2["summary"]["harvestable_short_term_loss_usd"] == "2400.00"
    assert r2["summary"]["estimated_tlh_tax_savings_usd"] == "768.00"
    assert any(t["action"] == "HARVEST_SWAP" for t in r2["trade_plan"])
    passed += 1
    print("  [PASS] Test 3: Exact Decimal TLH tax savings ($768.00) & swap trade verified")

    # Test 4: IRS 30-day Wash-Sale violation (PORT-003) + Target Sum Error (PORT-001) + Missing replacement (PORT-005)
    t4_data = build_sample_portfolio()
    t4_data["target_allocation"]["Cash"] = "25.0"  # sum = 115% -> PORT-001
    t4_data["recent_buys"] = [{"ticker": "VXUS", "date": "2026-12-15", "shares": "10"}]  # -> PORT-003
    t4_data["holdings"][1]["replacement_ticker"] = ""  # -> PORT-005
    r4 = analyze_portfolio(t4_data)
    rule_ids_4 = {f["rule_id"] for f in r4["findings"]}
    assert {"PORT-001", "PORT-003", "PORT-005"}.issubset(rule_ids_4), f"Missing rules: {rule_ids_4}"
    assert r4["summary"]["estimated_tlh_tax_savings_usd"] == "0.00"
    passed += 1
    print("  [PASS] Test 4: Wash-sale block (PORT-003), invalid target sum (PORT-001), & missing replacement (PORT-005)")

    # Test 5: High-fee fund drag (PORT-006) + Isolated TemporaryDirectory Markdown & JSON export
    t5_data = build_sample_portfolio()
    t5_data["holdings"][0]["expense_ratio_bps"] = "75"
    r5 = analyze_portfolio(t5_data)
    assert "PORT-006" in {f["rule_id"] for f in r5["findings"]}
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_path = tmp / "rebalance_plan.md"
        json_path = tmp / "rebalance_plan.json"
        md_path.write_text(render_markdown(r5), encoding="utf-8")
        json_path.write_text(json.dumps(r5, indent=2), encoding="utf-8")
        assert md_path.exists() and "Portfolio Rebalancing & Tax-Loss Harvesting Plan" in md_path.read_text(encoding="utf-8")
        loaded = json.loads(json_path.read_text(encoding="utf-8"))
        assert loaded["score"] == r5["score"]
    passed += 1
    print("  [PASS] Test 5: High-fee drag (PORT-006) & isolated Markdown/JSON report exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Portfolio Rebalancing & Tax-Loss Harvesting Planner (100% Offline, Exact Decimal Math)"
    )
    parser.add_argument("--input", type=str, help="Path to input portfolio JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample portfolio JSON file to the given path")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_path = pathlib.Path(args.init_sample)
        out_path.write_text(json.dumps(build_sample_portfolio(), indent=2), encoding="utf-8")
        print(f"Sample portfolio written to {out_path}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    input_path = pathlib.Path(args.input)
    if not input_path.exists():
        print(f"Error: Input file not found: {input_path}", file=sys.stderr)
        return 1

    data = json.loads(input_path.read_text(encoding="utf-8"))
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
            f"Analysis complete: {report['portfolio_name']} | Score: {report['score']}/100 ({report['grade']})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
