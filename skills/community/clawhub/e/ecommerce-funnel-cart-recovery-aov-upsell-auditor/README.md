# E-Commerce Funnel, Cart-Recovery & AOV Upsell Auditor

A **zero-dependency, 100% offline** Python 3.10+ Shopify and DTC conversion-rate auditor using exact `decimal.Decimal` math to uncover checkout leaks, simulate abandoned-cart and AOV revenue upside, and audit paid acquisition unit economics.

## Key Features
- **Full-Funnel & Unit-Economics Analytics:** Computes PDP View Rate, ATC Rate, Checkout Completion, Cart Abandonment, AOV, RPS, Blended ROAS, CPA, and Net Contribution Profit.
- **Revenue-Lift Forecasting:** Quantifies exact monthly and annual upside from 12% cart recovery, 1-click post-purchase upsells, and closing mobile checkout gaps.
- **6 CRO Rules (`ECOM-001` to `ECOM-006`):** Catches forced account walls, weak cart-recovery sequences, mobile conversion gaps, missing express wallets, misaligned free-shipping thresholds, and unprofitable ROAS.
- **3-Touch Cart Recovery Blueprint:** Exports actionable Markdown (`ecom_audit.md`) and JSON (`ecom_audit.json`) reports.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter store funnel JSON
python3 app.py --init-sample store_funnel.json

# 3. Audit store funnel and export reports
python3 app.py --input store_funnel.json --output-md ecom_audit.md --output-json ecom_audit.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
