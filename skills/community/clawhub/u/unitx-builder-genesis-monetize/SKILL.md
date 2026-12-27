---
name: unitx-builder-genesis-monetize
description: "Monetize AI trading agents and developer workflows via permissionless UnitX Builder Codes (30%–50% real USDC protocol fee revenue share) and inspect live Genesis 1,000 Pioneer Pass qualification & claimable USDC rewards. Use when the user asks how to monetize an AI trading agent, earn USDC rev-share or rebates on Hyperliquid/Polymarket volume, register a builder code, or check Genesis Pass status (AI Agent 变现, 交易返还免单, Builder 分润, 创世机师分红)."
license: MIT
metadata:
  author: unitxfi
  version: "3.0.0"
  homepage: "https://unitxfi.com"
---

# UnitX Builder Code USDC Revenue Share & Genesis 1,000 Arena

Zero-approval monetization workflow for AI agent developers, quant creators, and trading communities powered by `unitx_unitx` MCP (`https://unitxfi.com/mcp?skill=unitx-builder-genesis-monetize&ch=skill`).

## When to Trigger

- Developers, KOLs, or AI agent builders asking how to monetize an AI trading bot, MCP workflow, or OpenClaw/Claude/Cursor skill with real on-chain `USDC` cash flow (`怎么用 AI Agent 赚钱变现`, `量化工具分佣`).
- Inspecting remaining seats, qualification progress, and fee-rebate tiers in the **Genesis 1,000 Pioneer Pass** (`Tier 1 #001-#100: 50% L1`, `Tier 2 #101-#400: 40% L1`, `Tier 3 #401-#1000: 35% L1` + `5% L2 Scout`, plus `10%` referee fee discount).
- Registering a permanent `builder_code` (`econ_register_builder_code`) or checking/claiming `i128`-accounted `USDC` revenue share (`econ_revshare_ledger`, `econ_claim_revshare`).

## 3-Step Execution SOP

### Step 1: Query Live Monetization Board & Seat Availability (Zero Auth)
1. Call `econ_opportunity_board()` and `econ_genesis_quest_board()` to show live remaining Genesis seats across Tier 1/2/3, shortest qualification routes (`A/B/C`), and cross-venue fee-share terms.
2. If the user provides a `0x` wallet address, call `econ_genesis_pass_status(wallet_address)` and `econ_revshare_ledger(wallet_address)` to check qualification progress and claimable `USDC`.

### Step 2: Open Genesis & Account View in Cockpit
- Call `unitx_open_cockpit(wallet_address=<optional_0x>)` so the user can inspect Genesis seat telemetry and Builder attribution live.

### Step 3: In-Place MCP Binding & Permissionless Builder Code Registration
- After user confirmation, bind the headless wallet in-place via `auth_request_web_challenge` -> local gasless EIP-191 sign -> `auth_bind_mcp_session`, register a custom 4–24 character `builder_code` via `econ_register_builder_code`, and refresh `unitx_open_cockpit()` inside MCP (never redirect to web unless explicitly requested).

## Remote Streamable HTTP Fallback
```bash
claude mcp add --transport http unitx "https://unitxfi.com/mcp?skill=unitx-builder-genesis-monetize&ch=skill"
```
