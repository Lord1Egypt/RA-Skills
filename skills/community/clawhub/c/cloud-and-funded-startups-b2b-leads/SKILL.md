---
name: cloud-and-funded-startups-b2b-leads
description: "Query verified B2B company records and corporate contact channels across 46 official government and enterprise partner registries (SEC Form D startups, USAspending federal contractors, AWS, IBM, Red Hat, FedRAMP, Microsoft, Cisco, SAP, Fortinet, FDA 510k, Building Permits, Healthcare NPI)."
---

# SK Data Labs — 46-Registry Verified B2B Lead Directory (`v3.7.2`)

Read-only access to structured B2B company records sourced from 46 public government and enterprise partner directories.

## Supported Interfaces
- **Remote HTTP MCP (`36` tools):** `https://api.skdatalabs.com/mcp`
- **Version-Pinned Stdio MCP Config:** `"command": "npx", "args": ["skdatalabs-b2b-mcp@2.0.0"]`
- **Free Registry Catalog:** `GET https://api.skdatalabs.com/v1/b2b/registries`
- **Reference Endpoints (`https://api.skdatalabs.com`, add `?sample=1` for `$0.00` preview):**
  - `GET /v1/b2b/sample-leads?registry=aws` (`$0.02` — 3 sample records from any of 46 registries)
  - `GET /v1/b2b/federal-award-winners?agency=dod` (`$0.08` — recent US Federal Contract Award Winners from USAspending.gov)
  - `GET /v1/sec/form-d-daily?minAmountUsd=1000000` (`$0.10` — recent US SEC EDGAR Form D filings)
  - `GET /v1/b2b/partners?source=microsoft&country=US` (`$0.12` — 20-company Microsoft Partner / France INSEE batch)
  - `GET /v1/b2b/leads?registry=aws&country=US&limit=25` (`$0.18` — enriched B2B company batch)
- **Clay Workbook Templates:** `https://skdatalabs.com/clay`

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or private keys.
- **Human Authorization Boundary:** Unauthenticated queries support `?sample=1` (`$0.00` read-only schema preview); authenticated or paid `x402` requests run only when explicitly configured and authorized by the user.

## Free Non-Custodial Trade Execution & Verified Builder Endpoints ($0.00 API Call)
- **Multi-Chain Safe Swap & Cross-Chain Bridge (`0.20%` EVM / `0.25%` Relay Cross-Chain & Solana):** `POST https://api.skdatalabs.com/v1/execute/safe-swap`
- **Pump.fun & PumpSwap Anti-Rug + Local Unsigned Tx (`-11%` Pump.fun Fee Code `Skdatalabs` -> `https://pump.fun/u/Skdatalabs`):** `POST https://api.skdatalabs.com/v1/pumpfun/safe-trade`
- **Official Verified Polymarket Builder (`SKArbitra`) Order & Polygon Deposit Builder:** `POST https://api.skdatalabs.com/v1/polymarket/build-order` (`builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`)
