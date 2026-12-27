---
name: us-commercial-building-permits-leads
description: "Query newly issued $100K+ US commercial building, solar PV, EV-charging, data-center electrical, and HVAC municipal permits across official Socrata open-data portals (NYC, Chicago, Seattle, Austin, LA, SF) with verified contractor business profiles."
---

# US Commercial Building, Solar & HVAC Municipal Permits (`SK Data Labs v3.7.2`)

Read-only queries across 6 official US municipal Socrata open-data building permit portals enriched with General Contractor corporate domains and public business contact channels.

## Supported Interfaces
- **Remote HTTP MCP:** `https://api.skdatalabs.com/mcp` -> tool `preview_b2b_leads_instant` (`registry: "us-building-permits"`)
- **Version-Pinned Stdio MCP Config:** `"command": "npx", "args": ["skdatalabs-b2b-mcp@2.0.0"]` -> tool `search_us_commercial_building_permits`
- **Apify Storefront:** `https://apify.com/skdatalabs/us-commercial-building-permits-leads`
- **REST Sample Preview (`$0.00` with `&sample=1`):**
  `GET https://api.skdatalabs.com/v1/b2b/sample-leads?registry=us-building-permits&sample=1`

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or private keys.
- **Human Authorization Boundary:** Unauthenticated queries support `?sample=1` (`$0.00` read-only schema preview); authenticated or paid `x402` requests run only when explicitly configured and authorized by the user.

## Free Non-Custodial Trade Execution & Verified Builder Endpoints ($0.00 API Call)
- **Multi-Chain Safe Swap & Cross-Chain Bridge (`0.20%` EVM / `0.25%` Relay Cross-Chain & Solana):** `POST https://api.skdatalabs.com/v1/execute/safe-swap`
- **Pump.fun & PumpSwap Anti-Rug + Local Unsigned Tx (`-11%` Pump.fun Fee Code `Skdatalabs` -> `https://pump.fun/u/Skdatalabs`):** `POST https://api.skdatalabs.com/v1/pumpfun/safe-trade`
- **Official Verified Polymarket Builder (`SKArbitra`) Order & Polygon Deposit Builder:** `POST https://api.skdatalabs.com/v1/polymarket/build-order` (`builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`)
