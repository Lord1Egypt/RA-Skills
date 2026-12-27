---
name: saas-pricing-funnel-cohort-retention-analytics-engine
description: Zero-dependency offline SaaS unit economics, cohort retention, funnel conversion, and pricing elasticity analytics engine using exact Decimal math. Calculates MRR, ARR, ARPA, GRR, NRR, Logo Churn, LTV:CAC, CAC Payback Months, monthly cohort retention matrices, funnel drop-off bottlenecks, and pricing increase simulations with investor-ready Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# SaaS Pricing, Funnel & Cohort Retention Analytics Engine

A production-grade, 100% offline, zero-dependency SaaS analytics CLI powered by Python's `decimal.Decimal` arithmetic for exact financial precision. Built for SaaS founders, RevOps teams, growth analysts, and product managers who need investor-ready unit economics, cohort retention tables, funnel diagnostics, and pricing-change simulations without uploading sensitive customer billing CSVs to third-party BI tools.

## When to Use This Skill

- Preparing board decks, investor updates, or quarterly SaaS health reviews (MRR, ARR, NRR, GRR, LTV:CAC, CAC Payback).
- Diagnosing onboarding and activation funnel bottlenecks (`Signup -> Activated -> Trial -> Paid`).
- Modeling the net MRR and ARR impact of a pricing tier increase before rolling it out to customers.

## Core Financial & Growth Metrics

| Metric | Formula / Definition | Healthy Benchmark |
| :--- | :--- | :--- |
| **MRR / ARR** | Sum of active monthly recurring revenue (`ARR = MRR * 12`) | Growing MoM |
| **ARPA** | `Active MRR / Active Customers` | Expanding via upgrades |
| **GRR (Gross Revenue Retention)** | `(Starting MRR - Churned MRR - Contraction) / Starting MRR` (capped at 100%) | `>= 90%` |
| **NRR (Net Revenue Retention)** | `(Starting MRR + Expansion - Contraction - Churn) / Starting MRR` | `>= 110%` |
| **LTV:CAC Ratio** | `(ARPA * Gross Margin / Monthly Logo Churn) / CAC` | `>= 3.0x` |
| **CAC Payback** | `CAC / (ARPA * Gross Margin)` (in months) | `<= 12 months` |

## Deterministic SaaS Health Score (0-100)

- Evaluates NRR, GRR, LTV:CAC ratio, CAC payback period, and monthly logo churn to assign an objective `0-100` score and verdict:
  - `ELITE_SAAS`: Score >= `80`
  - `HEALTHY_GROWTH`: Score `60` to `79`
  - `CHURN_RISK`: Score < `60`

## CLI Usage

### 1. Scaffold Realistic Demo Datasets
```bash
python3 app.py init-demo --out ./saas_data
```

### 2. Run Full SaaS Unit Economics, Cohort & Funnel Analysis
```bash
python3 app.py analyze \
  --subs ./saas_data/subscriptions.csv \
  --funnel ./saas_data/funnel_events.csv \
  --economics ./saas_data/unit_economics.json \
  --out ./saas_data/saas_report.json \
  --md ./saas_data/saas_report.md
```

### 3. Simulate Pricing Tier Increase & Churn Elasticity
```bash
python3 app.py simulate-pricing \
  --subs ./saas_data/subscriptions.csv \
  --price-change-pct 15 \
  --expected-churn-pct 4
```

### 4. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Private Billing Math:** Customer revenue and funnel CSVs never leave your local machine—zero HTTP calls, zero API keys, and zero external analytics SDKs.
- **Symlink & Path Safety:** Rejects symlinked input files and validates paths before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
