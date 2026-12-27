---
name: hyperliquid-hip3-compliance-arbitrage
description: "Read-only corporate and sanctions KYB verification for Hyperliquid HIP-3 builder deployments, ticker symbols, and 0x deployer addresses cross-referenced against US SEC EDGAR, Global GLEIF LEI, and 26,342+ OFAC/CSL entries (SKVerity v3.7.2)."
---

# Hyperliquid HIP-3 Market & Builder KYB Verification (`SKVerity v3.7.2`)

Evaluates Hyperliquid HIP-3 permissionless perp markets and deployer `0x` addresses against official US Treasury OFAC SDN / Trade.gov CSL sanctions lists, Global GLEIF LEI records, and US SEC EDGAR filings.

## Supported Interfaces
- **Remote HTTP MCP:** `https://api.skdatalabs.com/mcp` -> tool `verify_hyperliquid_hip3_compliance`
- **Version-Pinned Stdio MCP Config:** `"command": "npx", "args": ["skdatalabs-b2b-mcp@2.0.0"]`
- **REST Endpoint (`$0.06` x402 / 1 API credit; `?sample=1` free read-only preview):**
  `GET https://api.skdatalabs.com/v1/kyb/hyperliquid-hip3?coin=XYZ&sample=1`
- **Returned Fields:** `verdict` (`PASS | REVIEW | BLOCK`), `hip3MarketMetadata`, `deployerOfacScreening`, `referenceEntityKyb`, and SHA-256 `_provenance`.

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or private keys.
- **Human Authorization Boundary:** Unauthenticated queries support `?sample=1` (`$0.00` read-only schema preview); authenticated or paid `x402` requests run only when explicitly configured and authorized by the user.

## Free Non-Custodial Trade Execution & Verified Builder Endpoints ($0.00 API Call)
- **Multi-Chain Safe Swap & Cross-Chain Bridge (`0.20%` EVM / `0.25%` Relay Cross-Chain & Solana):** `POST https://api.skdatalabs.com/v1/execute/safe-swap`
- **Pump.fun & PumpSwap Anti-Rug + Local Unsigned Tx (`-11%` Pump.fun Fee Code `Skdatalabs` -> `https://pump.fun/u/Skdatalabs`):** `POST https://api.skdatalabs.com/v1/pumpfun/safe-trade`
- **Official Verified Polymarket Builder (`SKArbitra`) Order & Polygon Deposit Builder:** `POST https://api.skdatalabs.com/v1/polymarket/build-order` (`builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`)
