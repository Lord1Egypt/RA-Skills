---
name: saaspulse-unit-economics
description: Deterministic Micro-SaaS & AI startup unit economics modeler — calculates MRR, ARR, Gross Margin after LLM API costs, LTV:CAC, CAC Payback Months, and 12-month growth forecasts.
---

# SaaSPulse — Micro-SaaS Unit Economics & AI Margin Modeler

Never price your SaaS or AI product blindly. **SaaSPulse** runs exact, zero-dependency unit economics math to compute your real Gross Margin (after LLM token costs), LTV:CAC ratio, CAC payback period, and 12-month revenue trajectory.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Evaluate SaaS pricing tiers, AI API token margins, churn impact, or ad-spend payback before scaling.
- Generate an investor-ready or founder-ready **12-Month MRR & Profitability Forecast**.

---

## Step 1: Run the Deterministic Unit Economics Engine

```bash
python scripts/saas_economics.py \
  --customers 100 \
  --arpu 29 \
  --monthly-churn-pct 4.5 \
  --cac 80 \
  --ai-cogs-per-user 3.5 \
  --new-customers-per-month 20
```

---

## Step 2: Deliver the Founder Action Memo

1. **Core Metrics Dashboard:** MRR, ARR, Gross Margin %, LTV, LTV:CAC (target `>= 3.0x`), CAC Payback (target `<= 4–6 months`), and `unit_economics_score (0–100)`.
2. **12-Month Growth Table:** Month 1, 3, 6, and 12 active customers, MRR, and net monthly profit.
3. **Top 3 Pricing & Retention Levers:** Concrete steps to fix any flagged warning (e.g., annual plan upfront cashflow, tiered AI quotas, or onboarding churn fixes).
