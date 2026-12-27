#!/usr/bin/env python3
"""
SaaSPulse — Deterministic Micro-SaaS Unit Economics & AI Margin Modeler (Zero Dependencies)

Computes MRR, ARR, Gross Margin (after AI/LLM API + hosting COGS), Customer Lifetime Value (LTV),
LTV:CAC Ratio, CAC Payback Months, and a 12-month compounding growth forecast.

Usage:
  python scripts/saas_economics.py --customers 120 --arpu 29 --monthly-churn-pct 4.5 \
    --cac 85 --ai-cogs-per-user 3.5 --new-customers-per-month 25
"""

import argparse
import json
import sys
from typing import Any, Dict, List


def model_saas_economics(
    customers: int,
    arpu: float,
    monthly_churn_pct: float,
    cac: float,
    ai_cogs_per_user: float = 2.0,
    fixed_monthly_cost: float = 250.0,
    new_customers_per_month: int = 15,
) -> Dict[str, Any]:
    cust = max(1, int(customers))
    price = max(0.01, float(arpu))
    churn_rate = max(0.001, float(monthly_churn_pct) / 100.0)
    cac_val = max(0.0, float(cac))
    cogs_user = max(0.0, float(ai_cogs_per_user))
    fixed_cost = max(0.0, float(fixed_monthly_cost))
    new_cust = max(0, int(new_customers_per_month))

    mrr = round(cust * price, 2)
    arr = round(mrr * 12, 2)
    gross_profit_per_user = price - cogs_user
    gross_margin_pct = round((gross_profit_per_user / price) * 100, 1)

    avg_lifetime_months = round(1.0 / churn_rate, 1)
    ltv = round(max(0.0, gross_profit_per_user * avg_lifetime_months), 2)
    ltv_cac_ratio = round(ltv / cac_val, 2) if cac_val > 0 else 99.0
    cac_payback_months = round(cac_val / gross_profit_per_user, 1) if gross_profit_per_user > 0 else 999.0
    monthly_net_profit = round((cust * gross_profit_per_user) - fixed_cost - (new_cust * cac_val), 2)

    # 12-month projection
    forecast: List[Dict[str, Any]] = []
    cur_cust = float(cust)
    for month in range(1, 13):
        churned = cur_cust * churn_rate
        cur_cust = max(0.0, cur_cust - churned + new_cust)
        m_mrr = round(cur_cust * price, 2)
        m_profit = round((cur_cust * gross_profit_per_user) - fixed_cost - (new_cust * cac_val), 2)
        if month in {1, 3, 6, 12}:
            forecast.append({
                "month": month,
                "active_customers": int(round(cur_cust)),
                "mrr_usd": m_mrr,
                "net_monthly_profit_usd": m_profit,
            })

    warnings: List[str] = []
    score = 100
    if gross_margin_pct < 70:
        score -= 25
        warnings.append(f"Low AI SaaS Gross Margin ({gross_margin_pct}% < 70%). Optimize LLM token costs or raise ARPU.")
    if ltv_cac_ratio < 3.0:
        score -= 25
        warnings.append(f"Weak LTV:CAC ratio ({ltv_cac_ratio}x < 3.0x). Lower CAC or reduce monthly churn.")
    if cac_payback_months > 6.0:
        score -= 15
        warnings.append(f"Slow CAC Payback ({cac_payback_months} months > 6 months). Offer annual billing discounts.")
    if monthly_churn_pct > 6.0:
        score -= 20
        warnings.append(f"High monthly churn ({monthly_churn_pct}% > 6%). Prioritize onboarding & retention before scaling ads.")

    score = max(0, min(100, score))
    verdict = "VENTURE_HEALTHY" if score >= 80 else ("NEEDS_UNIT_TUNING" if score >= 55 else "UNPROFITABLE_SCALE_RISK")

    return {
        "current_mrr_usd": mrr,
        "current_arr_usd": arr,
        "gross_margin_pct": gross_margin_pct,
        "avg_customer_lifetime_months": avg_lifetime_months,
        "ltv_usd": ltv,
        "ltv_cac_ratio": ltv_cac_ratio,
        "cac_payback_months": cac_payback_months,
        "current_monthly_net_profit_usd": monthly_net_profit,
        "unit_economics_score": score,
        "verdict": verdict,
        "warnings": warnings or ["Strong SaaS unit economics — safe to invest in growth!"],
        "milestone_forecast": forecast,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="SaaSPulse — Micro-SaaS Unit Economics & AI Margin Modeler")
    parser.add_argument("--customers", type=int, required=True, help="Current active paying customers")
    parser.add_argument("--arpu", type=float, required=True, help="Average monthly revenue per user (USD)")
    parser.add_argument("--monthly-churn-pct", type=float, default=5.0, help="Monthly logo churn percentage (e.g. 5.0)")
    parser.add_argument("--cac", type=float, default=60.0, help="Customer Acquisition Cost (USD)")
    parser.add_argument("--ai-cogs-per-user", type=float, default=2.5, help="Monthly AI/API + hosting cost per user (USD)")
    parser.add_argument("--fixed-monthly-cost", type=float, default=200.0, help="Monthly fixed overhead (USD)")
    parser.add_argument("--new-customers-per-month", type=int, default=15, help="New paying customers acquired per month")
    args = parser.parse_args()
    print(json.dumps(model_saas_economics(**vars(args)), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
