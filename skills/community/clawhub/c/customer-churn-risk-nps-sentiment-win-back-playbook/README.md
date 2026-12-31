# Customer Churn-Risk, NPS Sentiment & Win-Back Playbook

A **zero-dependency, 100% offline** Python 3.10+ Customer Success engine that scores SaaS churn risk (`0-100`), calculates exact `decimal.Decimal` portfolio NPS & ARR-at-risk, tags NPS verbatims, and builds tailored win-back playbooks.

## Key Features
- **Exact `Decimal` NPS & ARR-at-Risk Math:** Computes portfolio NPS (`-100` to `+100`), Total MRR/ARR, Critical Red ARR-at-Risk, Elevated Amber ARR, and Healthy Expansion ARR.
- **Per-Account Churn-Risk Scoring (0-100):** Evaluates usage decay, seat utilization, NPS detractor sentiment, open P1 tickets, sponsor departure, failed payments, and renewal urgency.
- **6 Retention Governance Rules (`CS-001` to `CS-006`):** Catches imminent renewal risk, shelfware usage collapse, sponsor departures, P1 escalations, involuntary billing churn, and overdue QBRs.
- **Actionable Playbooks:** Generates Executive Save Plans for at-risk accounts and expansion plays for Healthy Promoters.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter customer portfolio JSON
python3 app.py --init-sample customers.json

# 3. Analyze churn risk and export reports
python3 app.py --input customers.json --output-md churn_report.md --output-json churn_report.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
