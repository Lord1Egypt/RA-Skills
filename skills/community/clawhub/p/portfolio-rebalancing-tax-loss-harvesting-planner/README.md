# Portfolio Rebalancing & Tax-Loss Harvesting Planner

A **zero-dependency, 100% offline** Python 3.10+ quantitative portfolio rebalancing and tax-loss harvesting (TLH) engine using exact `decimal.Decimal` arithmetic.

## Key Features
- **Exact `Decimal` Financial Math:** Zero floating-point rounding drift across portfolio valuations, cost basis, allocation percentages, and tax savings.
- **Cash-Flow-First Rebalancing:** Routes `new_cash_contribution` into underweight asset classes first so you rebalance with minimal realized capital gains.
- **IRS 30-Day Wash-Sale Protection:** Checks `recent_buys` within 30 calendar days and validates replacement tickers so harvested losses are never disallowed.
- **6 Governance Rules (`PORT-001` to `PORT-006`):** Scores every portfolio `0-100` for allocation integrity, drift breaches, wash-sale compliance, single-position concentration, unharvested tax losses, and expense-ratio fee drag.
- **Executive Exports:** Outputs a clean Markdown trade & tax plan (`rebalance_plan.md`) and structured JSON (`rebalance_plan.json`).

## Quick Start
```bash
# 1. Verify all 5 built-in isolated tests pass
python3 app.py --self-test

# 2. Create a starter portfolio JSON
python3 app.py --init-sample portfolio.json

# 3. Generate rebalancing & tax-loss harvesting reports
python3 app.py --input portfolio.json --output-md rebalance_plan.md --output-json rebalance_plan.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
