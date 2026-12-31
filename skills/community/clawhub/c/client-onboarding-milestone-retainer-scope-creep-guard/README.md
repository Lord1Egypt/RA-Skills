# Client Onboarding, Milestone & Retainer Scope-Creep Guard

A **zero-dependency, 100% offline** Python 3.10+ agency delivery and retainer governance engine using exact `decimal.Decimal` math to track retainer burn, detect unbilled scope creep, protect gross margins, and auto-draft client-ready Change Orders.

## Key Features
- **Exact `Decimal` Retainer & Margin Math:** Computes in-scope hours, unapproved out-of-scope hours, utilization (`%`), unbilled leakage (`$`), effective hourly rate, and actual gross margin (`%`).
- **6 Delivery Governance Rules (`ONB-001` to `ONB-006`):** Catches unsigned SOWs / unpaid kickoff deposits, unapproved scope creep, >100% hour overburn, overdue or unsigned milestones, incomplete onboarding, and margin compression.
- **Auto-Drafted Change Orders:** Instantly builds a client-ready Change Order table and approval note whenever out-of-scope hours are logged.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter client engagement JSON
python3 app.py --init-sample retainer_engagement.json

# 3. Audit retainer and export reports
python3 app.py --input retainer_engagement.json --output-md retainer_guard_report.md --output-json retainer_guard_report.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
