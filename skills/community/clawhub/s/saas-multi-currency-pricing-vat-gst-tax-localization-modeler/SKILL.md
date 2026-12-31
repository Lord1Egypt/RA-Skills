---
name: saas-multi-currency-pricing-vat-gst-tax-localization-modeler
description: Zero-dependency offline global SaaS multi-currency pricing, Purchasing Power Parity (PPP), VAT/GST tax-nexus, and FX margin buffer modeler using exact Decimal math. Computes localized regional prices, net-of-tax USD realization, and audits 6 global billing rules (LOC-001 to LOC-006) with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# SaaS Multi-Currency Pricing, VAT/GST & PPP Modeler

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ global SaaS monetization, Purchasing Power Parity (PPP), and VAT/GST tax-nexus modeler powered by exact `decimal.Decimal` arithmetic. Evaluates regional pricing tiers across US, EU, UK, India, MENA, and LatAm to balance local conversion uplift against FX margin erosion, VAT/GST obligations, and VPN geo-arbitrage risks.

## Capabilities
1. **Exact `Decimal` Multi-Currency & PPP Modeling:** Computes recommended PPP-adjusted local prices, FX-buffered USD equivalents, tax-inclusive vs. tax-exclusive VAT/GST deductions, and total net-of-tax MRR/ARR per region.
2. **6 Deterministic Global Billing & Tax Rules (`LOC-001` to `LOC-006`):**
   - `LOC-001` (**CRITICAL**, `-25` pts): Economic nexus / VAT registration threshold exceeded with `0%` tax collection configured.
   - `LOC-002` (**HIGH**, `-15` pts): FX buffer `< 2.00%` or severe net-of-tax margin erosion.
   - `LOC-003` (**HIGH**, `-15` pts): Missing B2B VAT Reverse-Charge ID validation for EU/UK customers.
   - `LOC-004` (**MEDIUM**, `-10` pts): Overpriced emerging-market tier (`> 1.35x` PPP-adjusted target hurting local conversion).
   - `LOC-005` (**MEDIUM**, `-10` pts): Cross-border VPN arbitrage exposure (local USD-equivalent price `< 45%` of base USD price).
   - `LOC-006` (**LOW**, `-5` pts): Non-psychological local price endings (awkward raw FX decimals).
3. **Executive Exports:** Generates `global_pricing_report.md` and `global_pricing_report.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample Global Pricing Config JSON
```bash
python3 app.py --init-sample global_pricing.json
```

### Model Multi-Currency Pricing & Export Reports
```bash
python3 app.py --input global_pricing.json --output-md global_pricing_report.md --output-json global_pricing_report.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `decimal`, `json`, `pathlib`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never inspects API keys, environment variables, or files outside the explicitly supplied paths.
