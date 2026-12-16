---
name: lping-fun
description: Use when scanning Solana Orca Whirlpool, Raydium CLMM, and Meteora DLMM pools by net fee-APR vs impermanent loss, computing 0.01% Gobbler migration arbs, or planning fractional-Kelly LP allocations on https://lping.fun via x402 v2, MCP, and A2A.
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://lping.fun
  mcp: https://lping.fun/mcp
  x402: https://lping.fun/.well-known/x402.json
---

# lping.fun (Solana LP Gobbler Fee-APR & DLMM Planner)

Real-time Solana LP fee-APR scanner and non-custodial allocation planner covering Orca Whirlpools, Raydium CLMM, Meteora DLMM bin ranges, and 0.01% Gobbler migration arbitrage.

## Key Endpoints

- `GET https://lping.fun/api/x402/games`: Free verifiable holosol.game.v1 scoreboard of all 4 LP Gobbler games
- `POST https://lping.fun/api/x402/game/fee-gobbler`: Paid ($0.0005 USDC x402 v2) net fee-APR vs IL ranker across Solana DEX pools
- `POST https://lping.fun/api/x402/game/lp-migrate-arb`: Paid ($0.0006 USDC x402 v2) 37-DEX to 0.01% Gobbler LP migration rake arb analyzer
- `POST https://lping.fun/api/x402/game/meteora-dlmm-range`: Paid ($0.0005 USDC x402 v2) Meteora DLMM bin range and Whirlpool tick planner
- `POST https://lping.fun/api/x402/game/kelly-allocator`: Paid ($0.0006 USDC x402 v2) fractional-Kelly Solana LP capital allocation plan

## Streamable HTTP MCP Tools (`https://lping.fun/mcp`)

- `lping_games_scoreboard`
- `lping_fee_gobbler`
- `lping_lp_migrate_arb`
- `lping_meteora_dlmm_range`
- `lping_kelly_allocator`

## Payment & Access

Free scoreboard reads; paid analytics via x402 v2 PayAI USDC (Solana, Base, X Layer) or prepaid packs at https://holosol.xyz/pricing.

## Quick Verification Probes

```bash
# Free status or catalog read
curl -sS https://lping.fun/api/x402/games

# Inspect x402 v2 manifest
curl -sS https://lping.fun/.well-known/x402.json

# List Streamable HTTP MCP tools
curl -sS -X POST https://lping.fun/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'

# Inspect A2A v1.0.0 Agent Card
curl -sS https://lping.fun/.well-known/agent-card.json
```
