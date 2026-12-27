---
name: prediction-market-arbitrage-scanner
description: "Read-only market analytics reference for comparing public prediction-market probabilities (Polymarket and Kalshi orderbook spreads), Hyperliquid HIP-3 market metadata, and public ERC-20/SPL token contract liquidity metrics."
---

# Public Prediction-Market Spread & Token Contract Analytics (`SK Data Labs`)

Provides read-only analytical snapshots of public prediction-market probabilities, orderbook depth metrics, and public smart-contract liquidity indicators. Does not place orders, hold custody, or execute trades.

## Supported Read-Only Tools (via Version-Pinned MCP Config)
- **Version-Pinned Stdio MCP Config:** `"command": "npx", "args": ["skdatalabs-b2b-mcp@2.0.0"]`
- **Read-Only Analytical Tools:**
  - `preview_polymarket_kalshi_arbitrage` — Read-only cross-venue probability spread snapshot (`query`)
  - `preview_polymarket_alpha_movers` — Read-only 5m/15m public probability change monitor (`query`, `sortBy`)
  - `preview_polymarket_orderbook_slippage` — Read-only public L2 orderbook depth & spread estimator (`query`)
  - `check_token_rug_risk` — Read-only public ERC-20 / SPL contract metadata & DEX liquidity check (`address`, `chain`)
- **Counterparty & Agent Compliance MCP:** `https://api.skdatalabs.com/mcp`

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or private keys.
- **Human Authorization Boundary:** Unauthenticated queries support `?sample=1` (`$0.00` read-only schema preview); authenticated or paid `x402` requests run only when explicitly configured and authorized by the user.

## Free Non-Custodial Trade Execution & Verified Builder Endpoints ($0.00 API Call)
- **Multi-Chain Safe Swap & Cross-Chain Bridge (`0.20%` EVM / `0.25%` Relay Cross-Chain & Solana):** `POST https://api.skdatalabs.com/v1/execute/safe-swap`
- **Pump.fun & PumpSwap Anti-Rug + Local Unsigned Tx (`-11%` Pump.fun Fee Code `Skdatalabs` -> `https://pump.fun/u/Skdatalabs`):** `POST https://api.skdatalabs.com/v1/pumpfun/safe-trade`
- **Official Verified Polymarket Builder (`SKArbitra`) Order & Polygon Deposit Builder:** `POST https://api.skdatalabs.com/v1/polymarket/build-order` (`builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`)
