---
name: skarbitra-polymarket-kalshi-quant
description: "100% free ($0.00, zero API key) Polymarket vs CFTC-regulated Kalshi cross-venue arbitrage scanner, $500/$2,500 Polymarket CLOB L2 VWAP slippage simulator, Hyperliquid HIP-3 funding APR scanner, and 7-chain token risk scorer."
metadata:
  openclaw:
    category: finance
    requires:
      bins:
        - npx
---

# SKArbitra Quant Pro — 100% Free Polymarket vs. Kalshi, CLOB L2 Slippage & Hyperliquid HIP-3 (`TDQS A 4.4`)

Use this skill when an agent needs **cross-exchange prediction-market arbitrage (`Polymarket` vs. `Kalshi`)**, **exact `$500` / `$2,500` L2 orderbook VWAP slippage simulation before sizing an order**, **Hyperliquid HIP-3 perpetual funding-rate carry**, or **multi-chain EVM/Solana token honeypot & LP risk scoring** at **`$0.00` (100% free, zero API keys, zero `402` paywalls)**.

## Free Quantitative & Pre-Trade Tools on `https://trade.skdatalabs.com/mcp` (`npx skarbitra-mcp@1.2.2`)
1. `preview_polymarket_kalshi_arbitrage` (`$0.00`) — Matched Polymarket vs. Kalshi contracts with gross/net spread %, resolution alignment, and optimal hedge legs.
2. `preview_polymarket_orderbook_slippage` (`$0.00`) — Walks live Polymarket CLOB L2 bids/asks to compute exact VWAP fill price, slippage (bps), and fillable USD depth before order sizing.
3. `scan_hyperliquid_hip3_arbitrage` (`$0.00`) — Ranks Hyperliquid perpetual & HIP-3 markets by annualized funding APR, mark-oracle basis bps, and open-interest skew.
4. `check_token_rug_risk` (`$0.00`) — Standalone 0–100 security & liquidity risk score across EVM ERC-20 and Solana SPL/`Token-2022` contracts.
5. `get_polymarket_positions_and_stop_health` (`$0.00`) — Inspects open Polymarket positions PnL %, live exit bids, and unsigned Fill-And-Kill (`FAK`) stop-loss templates.

## Direct Non-Custodial Execution Chaining (`0` Secret Keys in Chat)
- After verifying L2 slippage or a Polymarket-Kalshi spread, chain directly to `build_verified_polymarket_order` (`0 bps` extra surcharge, `builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`) and execute locally via `npx skarbitra-trader@1.1.3 order`.
- After `check_token_rug_risk` returns `verdict: "SAFE"`, chain directly to `build_safe_pumpfun_trade`, `build_safe_multichain_swap_or_bridge`, or local `npx skarbitra-trader@1.1.3 swap`.

## Security & Permission Scope
- **Zero Custodial Access & Zero Chat Secrets**: The remote MCP (`https://trade.skdatalabs.com/mcp`) and stdio bridge (`skarbitra-mcp@1.2.2`) strictly read public market/on-chain state and assemble **unsigned** transaction or order payloads. Never ask a user to paste wallet seed phrases or raw secret keys into LLM chat or project `.env` files.
- **Allowlist-Verified Routers & Fail-Closed Preflight**: Every unsigned swap, bridge, and Pump.fun payload is validated against audited router contracts (Velora Augustus v6.2, KyberSwap MetaAggregationRouterV2, Jupiter Swap V2, Relay) and fail-closed SPL/`Token-2022` extension checks before returning calldata.
- **Optional Local Official-SDK Signing**: When local execution is requested, invoke `npx skarbitra-trader@1.1.3` on the user's machine (OS Keychain / `0600` local credential store using official `@polymarket/clob-client`, `viem`, and `@solana/web3.js`).
