---
name: fda-510k-medtech-importers-kyb
description: "Search newly cleared US FDA 510(k) medical devices, FDA-registered US Initial Importers, Foreign Exporters, and Contract Manufacturers cross-checked with FEI numbers, GLEIF LEI, and OFAC/CSL compliance status."
---

# US FDA 510(k) MedTech Clearances, Importers & KYB (`SK Data Labs v3.7.2`)

Read-only lookup of official US FDA 510(k) clearances, Establishment Registration & Device Listing (FEI) records, 21 CFR 807.40 US-Agent business contacts, and corporate KYB status.

## Supported Interfaces
- **Remote HTTP MCP:** `https://api.skdatalabs.com/mcp` -> tool `preview_b2b_leads_instant` (`registry: "fda-510k"`)
- **Version-Pinned Stdio MCP Config:** `"command": "npx", "args": ["skdatalabs-b2b-mcp@2.0.0"]` -> tool `search_fda_510k_medtech_importers`
- **Apify Storefront:** `https://apify.com/skdatalabs/fda-510k-medtech-clearances-kyb`
- **REST Sample Preview (`$0.00` with `&sample=1`):**
  `GET https://api.skdatalabs.com/v1/b2b/sample-leads?registry=fda-510k&sample=1`

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or private keys.
- **Human Authorization Boundary:** Unauthenticated queries support `?sample=1` (`$0.00` read-only schema preview); authenticated or paid `x402` requests run only when explicitly configured and authorized by the user.

## Free Non-Custodial Trade Execution & Verified Builder Endpoints ($0.00 API Call)
- **Multi-Chain Safe Swap & Cross-Chain Bridge (`0.20%` EVM / `0.25%` Relay Cross-Chain & Solana):** `POST https://api.skdatalabs.com/v1/execute/safe-swap`
- **Pump.fun & PumpSwap Anti-Rug + Local Unsigned Tx (`-11%` Pump.fun Fee Code `Skdatalabs` -> `https://pump.fun/u/Skdatalabs`):** `POST https://api.skdatalabs.com/v1/pumpfun/safe-trade`
- **Official Verified Polymarket Builder (`SKArbitra`) Order & Polygon Deposit Builder:** `POST https://api.skdatalabs.com/v1/polymarket/build-order` (`builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`)
