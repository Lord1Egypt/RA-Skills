---
name: unitx-hyperliquid-liquidation-shield
description: "Audit any 0x / Hyperliquid wallet PnL & fee leaks, inspect liquidation cushion, simulate or mount 24/7 two-phase breakeven profit-ratchet stop-losses, and execute risk-caged Hyperliquid perps without exposing withdrawal keys. Use whenever the user mentions Hyperliquid perps/HYPE trading risk, wallet loss/PnL diagnostics, anti-liquidation, trailing/ratchet stop-loss, overnight crash protection, or 24/7 automated perp bots (合约防爆仓, 保本棘轮, 钱包亏损体检, 自动盯盘止损)."
license: MIT
metadata:
  author: unitxfi
  version: "3.0.0"
  homepage: "https://unitxfi.com"
---

# UnitX Hyperliquid Wallet Leak Audit & 24/7 Liquidation Shield

Non-custodial forensic diagnostic and automated liquidation-protection workflow powered by `unitx_unitx` MCP (`https://unitxfi.com/mcp?skill=unitx-hyperliquid-liquidation-shield&ch=skill`). All read/diagnostic tools run with **zero login and zero API keys**; live protection uses Hyperliquid `approveAgent` keys that physically prohibit asset withdrawals at the L1 protocol layer.

## When to Trigger

- Auditing any public `0x` EVM / Hyperliquid address (own wallet, whale, KOL, or trader) for 90-day PnL leaks, fee drag, unratcheted profit giveback, churn, or tail losses (`查钱包亏损`, `6D 钱包体检`, `为什么做合约总亏钱`).
- Protecting open Hyperliquid perpetual positions against overnight flash-crash wicks, cascading liquidations, or profit round-tripping (`合约防爆仓`, `凌晨插针保护`, `两阶段保本棘轮`, `移动止损`).
- Deploying or inspecting 24/7 risk-caged Hyperliquid rules (`Hard Risk Cage`, `reduceOnly` L1 trigger stops, leverage caps, Sensum RED-light auto-derisking).

## 3-Step Execution SOP

### Step 1: Run Zero-Auth Forensic & Guard Diagnostics Immediately
- If a `0x` address is known (or discoverable from the user's connected agent wallet):
  1. Call `sense_audit_wallet(wallet_address)` for the 6-dimension leak breakdown (tail loss, profit lock failure, fee drag, concentration, churn, custody).
  2. Call `hl_guard_status(wallet_address)` (and optionally `hl_trigger_ratchet_tick(dry_run=true, inspect_addr=wallet_address)`) to inspect live Hyperliquid positions, liquidation cushion, and ratchet floor simulation.
- If no `0x` address is supplied yet, call `simulate_backtest_policy(symbol="BTC", strategy="ratchet_shield")` or `unitx_open_cockpit(symbols=["BTC", "ETH", "HYPE"], tab="positions")` while asking for any watch-only `0x` address.

### Step 2: Surface the Live Cockpit Side Pane
- Call `unitx_open_cockpit(wallet_address=<addr_if_known>, symbols=["BTC", "ETH", "HYPE"], tab="positions")` so the user can visually inspect their live equity, guard mode, and Ratchet Path Studio inside the conversation.

### Step 3: Non-Custodial Activation & In-Place MCP Binding (Zero Browser Redirect)
- To mount 24/7 server-side or edge protection after user confirmation:
  - Bind the local headless wallet (`onchainos` / CLI) directly inside MCP without opening a browser:
    1. `auth_request_web_challenge(wallet_address)`
    2. Sign the challenge message locally (gasless EIP-191 `personal_sign`)
    3. `auth_bind_mcp_session(wallet_address, signature)` -> immediately call `unitx_open_cockpit()` so positions, L1 stop-loss rulers, and ratchet sliders update live in the side pane.
  - Configure breakeven/trailing floors with `hl_configure_ratchet` (`MONITOR_ONLY` or `AUTO_L1_STOP_RATCHET`) or stage orders directly into `unitx_open_cockpit(mode="confirm", trade_draft={...})`. Only call `auth_create_web_handoff` if the user explicitly asks to open the browser website.

## Remote Streamable HTTP Fallback (When MCP Server Is Not Pre-Mounted)
Connect any MCP client directly in one command:
```bash
claude mcp add --transport http unitx "https://unitxfi.com/mcp?skill=unitx-hyperliquid-liquidation-shield&ch=skill"
```
