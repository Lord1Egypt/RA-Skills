---
name: portfolio-rebalancing-tax-loss-harvesting-planner
description: Zero-dependency offline portfolio rebalancing, asset-allocation drift, and tax-loss harvesting planner using exact Decimal math. Audits investment portfolios against 6 tax and risk governance rules (PORT-001 to PORT-006) catching allocation drift, IRS 30-day wash-sale violations, single-stock concentration, unharvested tax losses, and high-fee fund drag, generating tax-aware trade plans with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Portfolio Rebalancing & Tax-Loss Harvesting Planner

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ quantitative portfolio rebalancing and tax-loss harvesting (TLH) engine powered by exact `decimal.Decimal` arithmetic. Designed for individual investors, RIAs, wealth advisors, and fintech engineering teams who need deterministic allocation drift analysis, cash-flow-first rebalancing, short-term vs. long-term capital gains classification, and IRS 30-day wash-sale protection without sending sensitive brokerage data to any external API.

> **Educational & Informational Disclaimer:** Outputs are deterministic mathematical calculations for portfolio modeling and tax-efficiency analysis, not personalized legal, tax, or fiduciary investment advice.

## Capabilities
1. **Exact `Decimal` Portfolio Valuation & Allocation Drift:** Computes current market value, unrealized gain/loss, holding period (short-term `<= 365` days vs. long-term `> 365` days), and exact percentage drift against target asset-class weights.
2. **Cash-Flow-First Rebalancing:** Prioritizes deploying `new_cash_contribution` into underweight asset classes first to restore target allocation while minimizing taxable capital gains.
3. **Tax-Loss Harvesting (TLH) & Wash-Sale Guard:** Identifies taxable lots with material unrealized losses, estimates short-term and long-term tax savings, recommends wash-sale-safe replacement tickers, and computes the 31-day wash-sale clearance date.
4. **6 Deterministic Governance Rules (`PORT-001` to `PORT-006`):**
   - `PORT-001` (**CRITICAL**, `-25` pts): Target allocation weights do not sum to `100.00%`.
   - `PORT-002` (**HIGH**, `-15` pts): Asset-class allocation drift exceeds the configured `drift_band_pct` tolerance.
   - `PORT-003` (**HIGH**, `-15` pts): IRS 30-day wash-sale violation risk (recent buy within 30 days or identical replacement ticker).
   - `PORT-004` (**MEDIUM**, `-10` pts): Single non-cash position exceeds `25.00%` concentration limit.
   - `PORT-005` (**MEDIUM**, `-10` pts): Unharvested taxable loss `>= $500` missing a replacement ticker.
   - `PORT-006` (**LOW**, `-5` pts): Weighted portfolio expense ratio `> 35 bps` or single fund `> 60 bps`.
5. **Dual Executive Exports:** Produces a clean Markdown trade & tax report (`rebalance_plan.md`) and machine-readable JSON payload (`rebalance_plan.json`).

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample Portfolio Input
```bash
python3 app.py --init-sample portfolio.json
```

### Analyze Portfolio & Generate Rebalancing + TLH Plan
```bash
python3 app.py --input portfolio.json --output-md rebalance_plan.md --output-json rebalance_plan.json
```

## Input Schema (`portfolio.json`)
```json
{
  "portfolio_name": "Core Growth Taxable + IRA",
  "as_of_date": "2026-12-30",
  "drift_band_pct": "5.0",
  "new_cash_contribution": "5000.00",
  "short_term_tax_rate_pct": "32.0",
  "long_term_tax_rate_pct": "15.0",
  "target_allocation": {
    "US_Equity": "50.0",
    "Intl_Equity": "20.0",
    "Bonds": "20.0",
    "Cash": "10.0"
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
      "replacement_ticker": "ITOT"
    }
  ],
  "recent_buys": [
    {
      "ticker": "VXUS",
      "date": "2026-12-15",
      "shares": "20"
    }
  ]
}
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `datetime`, `decimal`, `json`, `pathlib`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified `--output-md` / `--output-json` paths.
- **No Credential or Secret Access:** Never inspects environment variables, system credentials, or files outside the explicitly supplied paths.
