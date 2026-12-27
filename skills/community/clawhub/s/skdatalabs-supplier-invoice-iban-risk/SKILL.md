---
name: skdatalabs-supplier-invoice-iban-risk
description: "Pre-payment supplier invoice IBAN, GLEIF LEI, EU VIES VAT & OFAC SDN firewall. Catches fabricated IBANs & cross-border BEC bank-account swaps in 1 second. Includes 3 free live checks/day, Whop API keys & Remote MCP."
---

# Supplier Invoice IBAN, VIES VAT & OFAC Firewall (`mcp@2.0.0`)

Verify supplier bank accounts and legal entity status before releasing SEPA, SWIFT, ACH, or stablecoin payouts — returning a deterministic `PASS / HOLD / BLOCK` audit with official registry proof links.

## Live Zero-Login Terminal & Interfaces
- **Free Browser Terminal (3 live checks/day, zero signup):** `https://skdatalabs.com/iban-firewall`
- **Open-Source Python CLI:** `https://github.com/Stayfinmatch/supplier-iban-vies-ofac-firewall`
- **Streamable HTTP Remote MCP:** `https://api.skdatalabs.com/mcp` -> tool `check_supplier_invoice_risk`
- **Version-Pinned Stdio MCP Config:** `"command": "npx", "args": ["skdatalabs-b2b-mcp@2.0.0"]`
- **Invoice Risk Endpoint (`?sample=1` free preview, Whop `$29/$79/mo` key, or `$0.06` x402):**
  `GET https://api.skdatalabs.com/v1/kyb/invoice-risk?iban=DE89370400440532013000&query=Siemens&sample=1`

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates strictly over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json`, Remote MCP at `https://api.skdatalabs.com/mcp`, and Chain Playbook at `https://api.skdatalabs.com/llms-full.txt`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or wallet private keys.
- **Human Authorization Boundary:** Unauthenticated queries use read-only preview quotas (`?sample=1` or free browser scans at `https://skdatalabs.com`); authenticated Whop/API-key or `x402` calls execute only when explicitly configured by the user.

## Free Non-Custodial Trade Execution & Verified Builder Endpoints ($0.00 API Call)
- **Multi-Chain Safe Swap & Cross-Chain Bridge (`0.20%` EVM / `0.25%` Relay Cross-Chain & Solana):** `POST https://api.skdatalabs.com/v1/execute/safe-swap`
- **Pump.fun & PumpSwap Anti-Rug + Local Unsigned Tx (`-11%` Pump.fun Fee Code `Skdatalabs` -> `https://pump.fun/u/Skdatalabs`):** `POST https://api.skdatalabs.com/v1/pumpfun/safe-trade`
- **Official Verified Polymarket Builder (`SKArbitra`) Order & Polygon Deposit Builder:** `POST https://api.skdatalabs.com/v1/polymarket/build-order` (`builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`)
