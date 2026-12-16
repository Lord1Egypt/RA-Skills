---
name: staccgoldmine-fun
description: Use when computing exact BigInt Solana mainnet Kash L2 prediction-market curve EV, slippage-aware fractional Kelly allocations, or building non-custodial unsigned Solana Kash buy/sell transactions on https://staccgoldmine.fun via x402 v2, MCP, and A2A.
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://staccgoldmine.fun
  mcp: https://staccgoldmine.fun/mcp
  x402: https://staccgoldmine.fun/.well-known/x402.json
---

# staccgoldmine.fun (Solana Kash L2 Prediction Skew & Unsigned Tx Builder)

Verifiable Solana mainnet Kash L2 prediction-market skew engine with exact BigInt payout multipliers, slippage-aware Kelly sizing, live telemetry charts, and non-custodial unsigned tx builders.

## Key Endpoints

- `GET https://staccgoldmine.fun/api/x402/games`: Free verifiable scoreboard of active Kash pots, exact L2 odds, and live slot
- `POST https://staccgoldmine.fun/api/x402/game/ev-calc`: Paid x402 v2 exact BigInt Kash L2 curve payout multiplier and break-even EV calculator
- `POST https://staccgoldmine.fun/api/x402/game/kelly-allocator`: Paid x402 v2 slippage-aware fractional Kelly allocator across live Kash markets
- `POST https://staccgoldmine.fun/api/x402/game/play-tx`: Paid x402 v2 unsigned Solana Kash buy/sell tx builder with mainnet simulation

## Streamable HTTP MCP Tools (`https://staccgoldmine.fun/mcp`)

- `goldmine_games_scoreboard`
- `goldmine_game_ev_calc`
- `goldmine_game_kelly_allocator`
- `goldmine_game_play_tx`
- `goldmine_hot_plays`
- `goldmine_beacon`
- `goldmine_rpc_health`
- `goldmine_tx_catalog`

## Payment & Access

Non-custodial unsigned transactions; paid routes via x402 v2 PayAI USDC or prepaid packs at https://holosol.xyz/pricing.

## Quick Verification Probes

```bash
# Free status or catalog read
curl -sS https://staccgoldmine.fun/api/x402/games

# Inspect x402 v2 manifest
curl -sS https://staccgoldmine.fun/.well-known/x402.json

# List Streamable HTTP MCP tools
curl -sS -X POST https://staccgoldmine.fun/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'

# Inspect A2A v1.0.0 Agent Card
curl -sS https://staccgoldmine.fun/.well-known/agent-card.json
```
