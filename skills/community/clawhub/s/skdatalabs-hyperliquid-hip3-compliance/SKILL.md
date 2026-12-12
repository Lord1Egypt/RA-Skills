---
name: skdatalabs-hyperliquid-hip3-compliance
description: "Pre-trade compliance, SEC/GLEIF corporate truth, and cross-builder arbitrage for Hyperliquid HIP-3 TradFi, stock, commodity, and pre-IPO perpetuals (xyz:NVDA, flx:TSLA, vntl:SPACEX, GOLD) and Hyperliquid 0x wallets via OFAC SDN screening and OI-cap squeeze alerts."
---

# Hyperliquid HIP-3 Compliance, Corporate Truth & Cross-Builder Arbitrage (`v2.6.1`)

Powered by **SK Data Labs** across two Base ERC-8004 Verified Agents:
- **`SKVerity — Global KYB & B2B` (`#1234430`)**: Pre-trade HIP-3 market, builder deployer & counterparty `0x` wallet compliance + SEC EDGAR / GLEIF LEI corporate truth.
- **`SKArbitra — Venue Arbitrage` (`#1234420`)**: Live cross-builder HIP-3 mark-price dispersion, delta-neutral annualized funding rate carry, and OI-cap squeeze alerts.

## 1. Pre-Trade HIP-3 Market, Builder & Counterparty Wallet KYB (`SKVerity`)
- **Remote MCP (`0` keys):** `https://sk-global-kyb-b2b-x402.injured187.workers.dev/mcp` -> tool `verify_hyperliquid_hip3_compliance` (`symbol`: `"xyz:NVDA"` or `"NVDA"`, optional `wallet`: `"0x..."`)
- **Local Stdio MCP:** `npx -y skdatalabs-b2b-mcp`
- **x402 Base Mainnet USDC (`$0.05`):** `GET https://sk-global-kyb-b2b-x402.injured187.workers.dev/v1/kyb/hyperliquid-hip3?symbol=NVDA`

## 2. Cross-Builder HIP-3 Price & Funding Arbitrage Scan (`SKArbitra`)
- **Remote MCP (`0` keys):** `https://polymarket-intel-x402.injured187.workers.dev/mcp` -> tool `scan_hyperliquid_hip3_arbitrage` (optional `query`: `"NVDA"`, `limit`: `10`)
- **x402 Base Mainnet USDC (`$0.02`):** `GET https://polymarket-intel-x402.injured187.workers.dev/v1/hl/hip3-arbitrage?limit=10`
