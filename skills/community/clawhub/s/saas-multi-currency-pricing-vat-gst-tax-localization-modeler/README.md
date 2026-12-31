# SaaS Multi-Currency Pricing, VAT/GST & PPP Modeler

A **zero-dependency, 100% offline** Python 3.10+ global SaaS pricing, Purchasing Power Parity (PPP), and VAT/GST tax-nexus modeler using exact `decimal.Decimal` arithmetic.

## Key Features
- **Exact `Decimal` Multi-Region Modeling:** Calculates PPP-adjusted local prices, FX buffers, VAT/GST tax liabilities, and net-of-tax USD realization per customer.
- **6 Global Billing & Tax Rules (`LOC-001` to `LOC-006`):** Catches uncollected economic nexus tax, thin FX buffers, missing B2B VAT reverse-charge, overpriced emerging markets, VPN geo-arbitrage, and odd local price endings.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter global pricing config JSON
python3 app.py --init-sample global_pricing.json

# 3. Run pricing model and export reports
python3 app.py --input global_pricing.json --output-md global_pricing_report.md --output-json global_pricing_report.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
