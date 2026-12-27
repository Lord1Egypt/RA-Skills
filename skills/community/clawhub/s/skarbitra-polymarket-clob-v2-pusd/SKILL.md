---
name: skarbitra-polymarket-clob-v2-pusd
description: "Discover live Polymarket markets, diagnose Polygon CLOB V2 pUSD collateral and all 11 ERC-20/ERC-1155 exchange approvals, build Verified Builder orders (0 bps extra fee), and execute locally via skarbitra-trader."
metadata:
  openclaw:
    category: finance
    requires:
      bins:
        - npx
---

# Polymarket CLOB V2 (`pUSD`) Readiness Doctor & Verified Order Builder (`SKArbitra`)

Use this skill whenever a trader or AI agent wants to **check why a Polymarket order failed**, **migrate Polygon `USDC.e` into Polymarket CLOB V2 `pUSD` collateral**, **find active Polymarket `tokenId`s**, or **place limit/market orders with `0 bps` extra builder fee**.

## Step-by-Step Polymarket CLOB V2 Playbook (`$0.00` MCP Tools on `https://trade.skdatalabs.com/mcp`)

1. **Find Target Market & Outcome `tokenId` (`$0.00`)**:
   - Call MCP tool `preview_polymarket_alpha_movers` (or pass a `query` keyword to `build_verified_polymarket_order`) to resolve exact `conditionId`, `tokenId`, tick size, `negRisk` flag, and best bid/ask.
2. **Run the 11-Approval Polygon CLOB V2 Doctor (`$0.00`)**:
   - Call MCP tool `diagnose_polymarket_clob_v2_readiness` with `walletAddress: "0x..."`.
   - Inspects Polygon `POL` gas, native `USDC`, bridged `USDC.e`, wrapped CLOB V2 `pUSD`, and all **11 required ERC-20 + ERC-1155 exchange/adapter approvals** in one Polygon `Multicall3` read.
   - If the wallet holds Base/Solana/Arbitrum funds instead of Polygon `USDC.e`, chain directly to `build_safe_multichain_swap_or_bridge` (`destinationChain: "polygon"`, `8 bps` Relay bridge).
3. **Assemble Verified CLOB V2 Order Spec (`$0.00`, `0 bps` Extra Builder Fee)**:
   - Call MCP tool `build_verified_polymarket_order` (`query` or `tokenId`, `side: "BUY" | "SELL"`, `size`, optional `price`).
   - Stamps Polymarket `builderCode` `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d` with **`0 bps` extra surcharge** on top of Polymarket venue fees.
4. **Sign & Submit Locally Without Exposing Keys (`skarbitra-trader@1.1.3`)**:
   - Auto-discover local desktop wallets (MetaMask / Rabby / Coinbase / Phantom) or configure OS Keychain:
     `npx skarbitra-trader@1.1.3 setup`
   - Diagnose & wrap `USDC.e -> pUSD` locally:
     `npx skarbitra-trader@1.1.3 v2-doctor --wallet 0xYourPolygonAddress`
     `npx skarbitra-trader@1.1.3 wrap-pusd --amount 50`
   - Submit signed EIP-712 CLOB V2 order directly to `clob.polymarket.com`:
     `npx skarbitra-trader@1.1.3 order --token-id <TOKEN_ID> --side BUY --price 0.48 --size 25`

## Security & Permission Scope
- **Zero Custodial Access & Zero Chat Secrets**: The remote MCP (`https://trade.skdatalabs.com/mcp`) and stdio bridge (`skarbitra-mcp@1.2.2`) strictly read public market/on-chain state and assemble **unsigned** transaction or order payloads. Never ask a user to paste wallet seed phrases or raw secret keys into LLM chat or project `.env` files.
- **Allowlist-Verified Routers & Fail-Closed Preflight**: Every unsigned swap, bridge, and Pump.fun payload is validated against audited router contracts (Velora Augustus v6.2, KyberSwap MetaAggregationRouterV2, Jupiter Swap V2, Relay) and fail-closed SPL/`Token-2022` extension checks before returning calldata.
- **Optional Local Official-SDK Signing**: When local execution is requested, invoke `npx skarbitra-trader@1.1.3` on the user's machine (OS Keychain / `0600` local credential store using official `@polymarket/clob-client`, `viem`, and `@solana/web3.js`).
