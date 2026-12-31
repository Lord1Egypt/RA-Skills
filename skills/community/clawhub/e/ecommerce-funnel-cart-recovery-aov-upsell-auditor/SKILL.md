---
name: ecommerce-funnel-cart-recovery-aov-upsell-auditor
description: Zero-dependency offline Shopify and DTC e-commerce funnel, cart-abandonment recovery, AOV upsell, and ROAS contribution-profit auditor using exact Decimal math. Audits stores against 6 CRO rules (ECOM-001 to ECOM-006) catching checkout friction, mobile conversion gaps, weak cart-recovery flows, missing express pay, and misaligned free-shipping thresholds with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# E-Commerce Funnel, Cart-Recovery & AOV Upsell Auditor

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ e-commerce Conversion Rate Optimization (CRO) and unit-economics engine for Shopify, WooCommerce, and DTC brands. Uses exact `decimal.Decimal` arithmetic to pinpoint funnel drop-offs, quantify abandoned-cart recovery and AOV upsell revenue upside, audit 6 CRO rules (`ECOM-001` to `ECOM-006`), and output an actionable 3-email cart-recovery blueprint without sending store analytics to any external API.

## Capabilities
1. **End-to-End Funnel & Unit-Economics Math:** Computes PDP View Rate, Add-to-Cart Rate, Cart-to-Checkout Rate, Checkout Completion Rate, Overall CVR, Cart Abandonment Rate, AOV, Revenue per Session (RPS), Blended ROAS, CPA, and Net Contribution Profit.
2. **Exact `Decimal` Revenue-Lift Simulator:** Models incremental monthly and annualized revenue from abandoned-cart recovery (`12%` target), optimal free-shipping threshold (`1.20x` AOV) + post-purchase upsells, and closing the mobile-vs-desktop conversion gap.
3. **6 Deterministic CRO Rules (`ECOM-001` to `ECOM-006`):**
   - `ECOM-001` (**CRITICAL**, `-25` pts): Forced account creation (no guest checkout) or checkout completion `< 40%`.
   - `ECOM-002` (**HIGH**, `-15` pts): High cart abandonment (`> 72%`) paired with weak/missing recovery flow (`< 3` emails or `< 8%` recovery).
   - `ECOM-003` (**HIGH**, `-15` pts): Severe mobile conversion gap (`mobile_sessions_pct >= 55%` and mobile CVR `< 60%` of desktop CVR).
   - `ECOM-004` (**MEDIUM**, `-10` pts): Missing 1-click express checkout (Apple Pay / Google Pay / Shop Pay).
   - `ECOM-005` (**MEDIUM**, `-10` pts): Misaligned free-shipping threshold (`< 1.05x` or `> 1.50x` AOV) or missing post-purchase upsell.
   - `ECOM-006` (**LOW**, `-5` pts): Unprofitable paid acquisition (`blended_roas < 2.50` or non-positive contribution profit).
4. **Ready-to-Deploy Cart Recovery & Upsell Playbook:** Exports `ecom_audit.md` and `ecom_audit.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample Store Funnel JSON
```bash
python3 app.py --init-sample store_funnel.json
```

### Audit Store Funnel & Generate CRO Report
```bash
python3 app.py --input store_funnel.json --output-md ecom_audit.md --output-json ecom_audit.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `decimal`, `json`, `pathlib`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never inspects environment variables, system credentials, or files outside the explicitly supplied paths.
