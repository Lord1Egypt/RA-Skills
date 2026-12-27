---
name: skarbitra-zero-custody-trading
description: "Trade Polymarket CLOB V2 (pUSD), scan fee-adjusted NegRisk & 5m/15m crypto arbitrage, block Pump.fun Token-2022 rugs, and execute allowlisted Solana Jupiter V2 & 7-chain EVM swaps/bridges with zero secret keys in LLM context."
metadata:
  openclaw:
    category: finance
    requires:
      bins:
        - npx
---

# SKArbitra — Two-Tier Zero-Custody Trading Box (`TDQS A 4.4` · `13` Grade-A Tools)

Use this umbrella skill when routing an AI agent across **Polymarket CLOB V2 (`pUSD`)**, **Polymarket vs. Kalshi & Hyperliquid HIP-3 quant scanners**, **Pump.fun / PumpSwap `Token-2022` anti-rug trading**, **Solana Jupiter Swap V2**, and **7-chain EVM DEX swaps & cross-chain Relay bridges**.

## Connect Tier 1 (Zero-Key Intelligence & Unsigned Builders — `https://trade.skdatalabs.com/mcp`)
- **Claude Code HTTP MCP:** `claude mcp add --transport http skarbitra https://trade.skdatalabs.com/mcp`
- **Pinned Local Stdio MCP (`0` dependencies, `0` secret env vars):** `npx skarbitra-mcp@1.2.2`
- **Glama TDQS Grade-A Audit (`4.4/5.0`, `0` flags):** `https://tdqs.dev/reports/q3hucz380o`

## Venue-by-Venue Workflow (`$0.00` Free Discovery & Unsigned Builders)
1. **Polymarket CLOB V2 (`pUSD`) & Readiness**:
   - Call `preview_polymarket_alpha_movers` (`$0.00`) to discover high-volume markets and live token IDs.
   - Call `diagnose_polymarket_clob_v2_readiness` (`$0.00`) to verify Polygon `POL` gas, `pUSD`, `USDC.e`, and all 11 ERC-20/ERC-1155 exchange approvals.
   - Call `build_verified_polymarket_order` (`$0.00`, `0 bps` extra builder fee, `builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`).
2. **Polymarket NegRisk Dutch-Book & 5m/15m Crypto Momentum (`$0.00`)**:
   - Call `scan_polymarket_negrisk_fee_adjusted_arb` for closed-set multi-outcome unit-sum arbitrage net of dynamic taker fees (`sumFeeAdjustedCost < 1.00`).
   - Call `scan_polymarket_5m_15m_updown_momentum` for BTC/ETH/SOL/XRP 5m & 15m spot-lag windows.
3. **Pump.fun / PumpSwap, Solana Jupiter V2 & 7-Chain EVM Swaps (`$0.00`)**:
   - Solana / Pump.fun mints: call `build_safe_pumpfun_trade` (fail-closed `PermanentDelegate` & `FreezeAuthority` preflight).
   - Solana Jupiter V2 (`15 bps`) or 7-chain EVM Velora v6.2 / KyberSwap v2 / Relay cross-chain bridge (`8 bps`): call `build_safe_multichain_swap_or_bridge`.
4. **Cross-Venue Quant, L2 Slippage & Token Risk Scanners (`$0.00` 100% Free Unlimited -> Chain Into Execution)**:
   - Tools (`$0.00`, 0 API keys): `preview_polymarket_kalshi_arbitrage`, `preview_polymarket_orderbook_slippage`, `scan_hyperliquid_hip3_arbitrage`, `check_token_rug_risk`, `get_polymarket_positions_and_stop_health`, `verify_polymarket_live_builder_status`.
   - Always chain actionable Polymarket signals into `build_verified_polymarket_order` (`builderCode` `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`) and SAFE token audits into `build_safe_pumpfun_trade`, `build_safe_multichain_swap_or_bridge`, or local `skarbitra-trader@1.1.3`.

## Tier 2 Local Official-SDK Execution (`skarbitra-trader@1.1.3`)
- Auto-discover local wallets & check readiness: `npx skarbitra-trader@1.1.3 setup` and `npx skarbitra-trader@1.1.3 v2-doctor --wallet 0xYourPolygonAddress`
- Execute locally via OS Keychain: `npx skarbitra-trader@1.1.3 negrisk-arb --dry-run` or `npx skarbitra-trader@1.1.3 swap --help`

## Security & Permission Scope
- **Zero Custodial Access & Zero Chat Secrets**: The remote MCP (`https://trade.skdatalabs.com/mcp`) and stdio bridge (`skarbitra-mcp@1.2.2`) strictly read public market/on-chain state and assemble **unsigned** transaction or order payloads. Never ask a user to paste wallet seed phrases or raw secret keys into LLM chat or project `.env` files.
- **Allowlist-Verified Routers & Fail-Closed Preflight**: Every unsigned swap, bridge, and Pump.fun payload is validated against audited router contracts (Velora Augustus v6.2, KyberSwap MetaAggregationRouterV2, Jupiter Swap V2, Relay) and fail-closed SPL/`Token-2022` extension checks before returning calldata.
- **Optional Local Official-SDK Signing**: When local execution is requested, invoke `npx skarbitra-trader@1.1.3` on the user's machine (OS Keychain / `0600` local credential store using official `@polymarket/clob-client`, `viem`, and `@solana/web3.js`).
