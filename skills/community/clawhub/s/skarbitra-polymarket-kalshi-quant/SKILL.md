---
name: skarbitra-polymarket-kalshi-quant
description: "Live Polymarket vs. Kalshi cross-venue arbitrage spreads, $500/$2,500 CLOB L2 orderbook slippage, 5m/15m whale movers, Hyperliquid HIP-3 funding APR & 7-chain token RugCheck. Supports 3 free browser scans/day, Whop API keys ($29/$79), Remote MCP & x402."
---

# SKArbitra Quant Pro — Polymarket vs. Kalshi Arbitrage, CLOB L2 & HIP-3 (`mcp@2.0.0`)

Use this skill whenever an AI agent or quantitative trading workflow needs real-time prediction-market arbitrage spreads, orderbook execution slippage, whale turnover spikes, Hyperliquid HIP-3 funding dispersion, or 7-chain token safety checks.

## Live Zero-Login Terminal & Interfaces
- **Free Browser Terminal (3 live scans/day, zero signup):** `https://skdatalabs.com/arbitrage`
- **Streamable HTTP Remote MCP (Claude, Cursor, Codex, ChatGPT):** `https://api.skdatalabs.com/mcp`
  - Tools: `preview_polymarket_kalshi_arbitrage`, `preview_polymarket_orderbook_slippage`, `preview_polymarket_alpha_movers`, `scan_hyperliquid_hip3_arbitrage`, `check_token_rug_risk`
- **Version-Pinned Stdio MCP Config:** `"command": "npx", "args": ["skdatalabs-b2b-mcp@2.0.0"]`
- **Open-Source Bot Template:** `https://github.com/Stayfinmatch/polymarket-kalshi-arbitrage-bot-template`
- **Full-Quota License Keys (`WHOP-...` or `mem_...` via `SKDATALABS_API_KEY`):** Starter `$29/mo` (5,000 calls) & Pro Desk `$79/mo` (25,000 calls) via `https://skdatalabs.com/arbitrage`

## REST Endpoints (`Authorization: Bearer <WHOP_OR_SKV_KEY>`)
- `GET https://api.skdatalabs.com/v1/arbitrage/polymarket-kalshi?query=fed`
- `GET https://api.skdatalabs.com/v1/polymarket/orderbook-slippage?query=bitcoin`
- `GET https://api.skdatalabs.com/v1/polymarket/alpha-movers?sortBy=momentum5m`
- `GET https://api.skdatalabs.com/v1/arbitrage/hyperliquid-hip3?query=NVDA`
- `GET https://api.skdatalabs.com/v1/crypto/token-rugcheck?address=0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913&chain=base`

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates strictly over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json`, Remote MCP at `https://api.skdatalabs.com/mcp`, and Chain Playbook at `https://api.skdatalabs.com/llms-full.txt`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or wallet private keys.
- **Human Authorization Boundary:** Unauthenticated queries use read-only preview quotas (`?sample=1` or free browser scans at `https://skdatalabs.com`); authenticated Whop/API-key or `x402` calls execute only when explicitly configured by the user.
