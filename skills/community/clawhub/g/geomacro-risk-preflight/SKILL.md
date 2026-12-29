---
name: geomacro-risk-preflight
description: Run a fail-closed pre-execution geopolitical, macro/FX, or critical-minerals risk check across 100+ countries via GeoMacro's 15-tool remote HTTP MCP server before cross-border payments, treasury actions, or supply-chain decisions.
---

# GeoMacro Risk Preflight

Use GeoMacro (`https://geomacro.live/api/mcp`) whenever an AI agent or human team needs to check country, corridor, macro/FX, or critical-mineral risk before executing an external action.

## Safety & Billing Rules
- **Always check free availability first** (`check_query_availability`) before any paid call.
- **Fail-closed at $0:** if primary evidence is insufficient, GeoMacro returns insufficient-evidence with zero charge.
- **Advisory only:** every verdict returns `execution_authorized: false`. Never execute transfers, trades, or approvals automatically without customer policy review.
- **Pricing:** `$0.05` FOCUSED, `$0.15` STANDARD, `$0.25` COMPLEX per eligible call (x402 v2 on Base, Polygon, Arc, BNB Smart Chain in USDC; X Layer in USDt0/USDC) or one-time credit packs (`$15`, `$30`, `$60`, never expire).
- **Cryptographic verification:** verify signed receipts anytime with `verify_risk_object` (free, Ed25519).

## Three Core Workflows

### 1. Cross-Border Treasury Preflight
Before initiating a cross-border payout or stablecoin settlement:
1. Call `check_query_availability` for the origin/destination corridor.
2. Call `corridor_risk` or `macro_fx_query` to inspect FX stress, capital controls, and sanctions exposure.
3. Gate the action using the returned advisory verdict (`CONTINUE`, `REDUCE_LIMIT`, `REQUIRE_APPROVAL`, or `PAUSE`).

### 2. AI Agent Pre-Action Guardrail
Before an autonomous agent executes a high-impact external action:
1. Call `catalog_discovery` or `check_query_availability` (free).
2. Call `risk_gate_decision_context` for the target country or entity scope.
3. Present the Ed25519-signed verdict and receipt to the user or policy engine for final execution approval.

### 3. Critical Minerals Sourcing Corridor Check
Before procuring lithium, cobalt, graphite, or rare earths:
1. Call `check_query_availability` for the sourcing country/mineral.
2. Call `critical_minerals_query` to evaluate export controls, mine-to-port disruptions, and supply risk.
3. Verify the receipt via `verify_risk_object` before saving to procurement audit logs.

## Links
- Website: https://geomacro.live
- Pricing: https://geomacro.live/pricing
- MCP Endpoint: https://geomacro.live/api/mcp
- x402 Manifest: https://geomacro.live/.well-known/x402.json
- Privacy: https://geomacro.live/privacy
- Terms: https://geomacro.live/terms
