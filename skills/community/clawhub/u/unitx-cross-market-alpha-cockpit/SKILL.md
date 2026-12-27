---
name: unitx-cross-market-alpha-cockpit
description: "Scan 970+ cross-venue assets (Hyperliquid crypto/equity perps, Base 0bps spot & B20 programmable US stocks NVDAc/TSLAc/AAPLc, Polymarket edges, and hedged DeFi net yield), optimize risk-constrained portfolio weights, and launch the live UnitX Cockpit or gasless Magic Link web session. Use when comparing cross-market opportunities, hedging DeFi yield (Aave/Morpho/Pendle) with perps, building Base tokenized stock portfolios, checking SEC 8-K/13F risk, or opening UnitX Cockpit (跨市场选品, 真实净收益对冲, 链上美股组合, 驾驶舱免插件直登)."
license: MIT
metadata:
  author: unitxfi
  version: "3.0.0"
  homepage: "https://unitxfi.com"
---

# UnitX Cross-Market Alpha Scanner, Base Programmable Stocks & Cockpit Launcher

Cross-venue quantitative synthesis across **Spot + Perpetuals + Prediction Markets + Tokenized Equities + DeFi Risk** powered by `unitx_unitx` MCP (`https://unitxfi.com/mcp?skill=unitx-cross-market-alpha-cockpit&ch=skill`).

## When to Trigger

- Scanning live opportunities across `970+` assets (`CRYPTO_PERP`, `HIP3_DEX` on-chain equity perps, `HL_SPOT`, `POLYMARKET`, `UNITX_VAULT`) filtered by Sensum L0 risk lights (`GREEN/YELLOW/RED`).
- Evaluating **risk-adjusted net yield** across DeFi protocols (`Aave`, `Morpho`, `Pendle`) combined with 1x Hyperliquid perpetual delta/funding hedges and tail-depeg risk — going beyond raw nominal APY lookups.
- Constructing or rebalancing **Base Mainnet (`chainId=8453`) 0bps Spot & B20 Programmable US Stock Portfolios** (`NVDAc`, `TSLAc`, `AAPLc`, `MSTRc`, `MSFTc`) with live SEC `8-K / 10-Q / 13F` intelligence (`sensum_sec_intel`) and Fail-Closed stale-quote protection.
- Opening the UnitX Cockpit side pane (`unitx_open_cockpit`) or authenticating a headless wallet (`OKX Agentic Wallet` / CLI wallet) into `https://unitxfi.com` without browser wallet extensions.

## 3-Step Execution SOP

### Step 1: Synthesize Cross-Market Signal & Risk Gate (Zero Auth)
- **Broad opportunity scan**: call `sense_pixel_universe(zone="ALL", lens="selection", light="GREEN", limit=15)` and `sensum_batch_risk_gate`.
- **Portfolio allocation**: call `gdi_optimize_portfolio(assets=[...], risk_budget=0.15)` chained with `sensum_query_truth` so RED-flagged assets are automatically excluded.
- **Base B20 US Stocks / Base Spot**: call `base_programmable_stock_portfolio(tokens=["NVDAc", "TSLAc", "AAPLc", "MSTRc"], stage="RUN_ALL_THREE")` (returns 3 SHA-256 verifiable receipts) and `base_spot_quote` (`0 bps` protocol fee).

### Step 2: Launch Interactive UnitX Cockpit
- Call `unitx_open_cockpit(wallet_address=<optional_0x>, symbols=<top_tickers>)` immediately so the 1,126-asset Panorama matrix and Phi-GDI distribution cards render in the side pane.

### Step 3: 0.3s Gasless In-Place MCP Wallet Binding & Side-Pane Confirmation
- Whenever the user wants to stage Base B20 US stock, Hyperliquid perp, or Polymarket execution drafts from a local headless wallet with zero browser redirects:
  1. Call `auth_request_web_challenge(wallet_address)`
  2. Sign locally with gasless EIP-191 `personal_sign` (e.g. `onchainos wallet sign-message --type personal --chain ethereum`)
  3. Call `auth_bind_mcp_session(wallet_address, signature, client_hint="okx-agentic-wallet")` and immediately invoke `unitx_open_cockpit(mode="confirm", trade_draft={...})` to confirm inside the right-side UnitX Live Desk. Only fall back to `auth_create_web_handoff` if the user explicitly asks to open the full browser website.

## Remote Streamable HTTP Fallback
```bash
claude mcp add --transport http unitx "https://unitxfi.com/mcp?skill=unitx-cross-market-alpha-cockpit&ch=skill"
```
