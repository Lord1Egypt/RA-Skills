# SaaS Pricing, Funnel & Cohort Retention Analytics Engine

A zero-dependency, 100% offline SaaS analytics CLI using exact `decimal.Decimal` arithmetic. Compute MRR, ARR, ARPA, GRR, NRR, LTV:CAC, CAC Payback Months, monthly cohort retention matrices, funnel drop-off bottlenecks, and pricing increase simulations locally without sharing sensitive customer revenue CSVs.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold realistic demo datasets
python3 app.py init-demo --out ./saas_data

# 3. Generate investor-ready SaaS report
python3 app.py analyze \
  --subs ./saas_data/subscriptions.csv \
  --funnel ./saas_data/funnel_events.csv \
  --economics ./saas_data/unit_economics.json \
  --out ./saas_data/saas_report.json \
  --md ./saas_data/saas_report.md

# 4. Simulate a +15% price increase with 4% expected churn
python3 app.py simulate-pricing --subs ./saas_data/subscriptions.csv --price-change-pct 15 --expected-churn-pct 4
```
