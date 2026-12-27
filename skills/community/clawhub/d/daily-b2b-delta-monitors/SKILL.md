---
name: daily-b2b-delta-monitors
description: "Query time-windowed (`since_hours=24` or `48`) incremental updates across newly registered US LLCs & Corporations, US SEC Form D startup filings, USAspending federal contract awards, and USDOT FMCSA motor carrier authorities via SKVerity v3.7.2."
---

# Incremental B2B & Regulatory Delta Queries (`since_hours` Reference · `v3.7.2`)

Use `since_hours` filters to retrieve only newly filed records within a specified lookback window, paired with `deltaWindow.cutoffUtc` for idempotent deduplication.

## Supported Endpoints (`https://api.skdatalabs.com`, add `&sample=1` for `$0.00` preview)
1. **Newly Formed US LLCs & Corporations (`$0.05` · MCP `verify_or_discover_us_state_businesses`):**
   `GET https://api.skdatalabs.com/v1/kyb/us-new-businesses?state=CT&since_hours=48&requireEmail=true&limit=15`
2. **Recent US Federal Contract Award Winners (`$0.08` · MCP `search_us_federal_contract_winners`):**
   `GET https://api.skdatalabs.com/v1/b2b/federal-award-winners?agency=dod&since_hours=72&minAmountUsd=100000&limit=15`
3. **New USDOT FMCSA Carrier Authorities (`$0.05` · MCP `verify_or_search_usdot_trucking_carriers`):**
   `GET https://api.skdatalabs.com/v1/kyb/usdot-carrier?mode=new_authorities&state=TX&since_hours=48&requireEmail=true&limit=15`
4. **Daily US SEC Form D Filings (`$0.10` · MCP `search_us_newly_funded_startups_form_d`):**
   `GET https://api.skdatalabs.com/v1/sec/form-d-daily?minAmountUsd=1000000&limit=15`

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or private keys.
- **Human Authorization Boundary:** Unauthenticated queries support `?sample=1` (`$0.00` read-only schema preview); authenticated or paid `x402` requests run only when explicitly configured and authorized by the user.

## Free Non-Custodial Trade Execution & Verified Builder Endpoints ($0.00 API Call)
- **Multi-Chain Safe Swap & Cross-Chain Bridge (`0.20%` EVM / `0.25%` Relay Cross-Chain & Solana):** `POST https://api.skdatalabs.com/v1/execute/safe-swap`
- **Pump.fun & PumpSwap Anti-Rug + Local Unsigned Tx (`-11%` Pump.fun Fee Code `Skdatalabs` -> `https://pump.fun/u/Skdatalabs`):** `POST https://api.skdatalabs.com/v1/pumpfun/safe-trade`
- **Official Verified Polymarket Builder (`SKArbitra`) Order & Polygon Deposit Builder:** `POST https://api.skdatalabs.com/v1/polymarket/build-order` (`builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`)
