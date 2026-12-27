---
name: skarbitra-polymarket-negrisk-and-5m-arb
description: "Scan closed-set Polymarket NegRisk multi-outcome events for net-of-taker-fee Dutch-book arbitrage (sumFeeAdjustedCost < $1.00), track 5m/15m BTC/ETH/SOL/XRP Up/Down spot-lag windows, and run non-custodial FOK execution locally."
metadata:
  openclaw:
    category: finance
    requires:
      bins:
        - npx
---

# Polymarket Fee-Adjusted NegRisk Arbitrage & 5m/15m Crypto Up/Down Playbook (`SKArbitra`)

Use this skill whenever an agent or quantitative trader asks for **risk-defined Polymarket multi-outcome Dutch-book arbitrage**, **NegRisk `sum(YES) < $1.00` opportunities net of dynamic taker fees**, or **short-horizon 5m / 15m BTC, ETH, SOL, and XRP Up/Down momentum setups**.

## 1. Closed-Set NegRisk Multi-Outcome Arbitrage (`$0.00` Free MCP Tool)
- Call `scan_polymarket_negrisk_fee_adjusted_arb` on `https://trade.skdatalabs.com/mcp` (`npx skarbitra-mcp@1.2.2`).
- **Strict Closed-Set Math**:
  - Filters out augmented / open-ended events (`negRiskOther` / `enableNegRisk` incomplete sets) so every candidate represents a true mutually exclusive partition paying `$1.00` `pUSD` at resolution.
  - Computes **live L2 best-ask depth** and **Polymarket dynamic parabolic taker fees** per leg, ranking events by `netEdgePerSetUsd = 1.00 - sumFeeAdjustedCost`.
- **Local Non-Custodial Execution (`skarbitra-trader@1.1.3`)**:
  - Preview live multi-leg Fill-Or-Kill (`FOK`) sizing with zero transactions sent:
    `npx skarbitra-trader@1.1.3 negrisk-arb --dry-run`
  - Run continuous local `24/7` scanner/executor loop (keys remain strictly in macOS Keychain / local `0600` store):
    `npx skarbitra-trader@1.1.3 auto-arb --interval-sec 20 --min-edge-bps 35 --max-usd 25 --dry-run`

## 2. 5m & 15m Crypto Up/Down Spot-Lag Scanner (`$0.00` Free MCP Tool)
- Call `scan_polymarket_5m_15m_updown_momentum` on `https://trade.skdatalabs.com/mcp` (filterable by `asset: "ALL" | "BTC" | "ETH" | "SOL" | "XRP"`).
- Compares live Binance/Coinbase spot returns and short-window realized volatility against Polymarket 5-minute and 15-minute Up/Down implied probabilities, returning exact outcome `tokenId`s ready for `build_verified_polymarket_order`.

## Security & Permission Scope
- **Zero Custodial Access & Zero Chat Secrets**: The remote MCP (`https://trade.skdatalabs.com/mcp`) and stdio bridge (`skarbitra-mcp@1.2.2`) strictly read public market/on-chain state and assemble **unsigned** transaction or order payloads. Never ask a user to paste wallet seed phrases or raw secret keys into LLM chat or project `.env` files.
- **Allowlist-Verified Routers & Fail-Closed Preflight**: Every unsigned swap, bridge, and Pump.fun payload is validated against audited router contracts (Velora Augustus v6.2, KyberSwap MetaAggregationRouterV2, Jupiter Swap V2, Relay) and fail-closed SPL/`Token-2022` extension checks before returning calldata.
- **Optional Local Official-SDK Signing**: When local execution is requested, invoke `npx skarbitra-trader@1.1.3` on the user's machine (OS Keychain / `0600` local credential store using official `@polymarket/clob-client`, `viem`, and `@solana/web3.js`).
