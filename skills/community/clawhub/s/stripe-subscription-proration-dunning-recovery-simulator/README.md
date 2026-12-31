# Stripe Subscription, Proration & Dunning-Recovery Simulator

A **zero-dependency, 100% offline** Python 3.10+ SaaS billing and involuntary-churn simulator using exact `decimal.Decimal` math.

## Key Features
- **Exact `Decimal` Mid-Cycle Prorations:** Calculates unused credits, prorated charges, net immediate invoices, and exact Stripe processing fees.
- **Dunning & Involuntary-Churn Forecast:** Quantifies monthly failed MRR, current vs. optimal recovery rates, and annualized ARR recovery upside.
- **6 Billing Resilience Rules (`BILL-001` to `BILL-006`):** Catches missing webhook idempotency, weak retry schedules, disabled Card Account Updater, missing pre-expiry reminders, short grace periods, and unbilled upgrade leakage.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter billing config JSON
python3 app.py --init-sample stripe_billing.json

# 3. Run simulation and export reports
python3 app.py --input stripe_billing.json --output-md stripe_billing_audit.md --output-json stripe_billing_audit.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
