---
name: surebets-fun
description: Use when scanning live mathematical surebets (sum(1/odds) < 1.0), computing deterministic Dutching stake splits and single-leg sharp EV edges, or inspecting Solana mainnet sBPFv3 blender_binary pm-AMM markets on https://surebets.fun via x402 v2, MCP, and A2A.
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://surebets.fun
  mcp: https://surebets.fun/mcp
  x402: https://surebets.fun/.well-known/x402.json
---

# surebets.fun (Mathematical Surebets, Dutching & Blender Binary pm-AMM)

Deterministic sports and binary prediction-market arbitrage engine scanning live surebets, computing exact Dutching stake splits and sharp-vs-soft EV edges, and inspecting Solana sBPFv3 blender_binary pm-AMM markets.

## Key Endpoints

- `GET https://surebets.fun/api/x402/games`: Free live verifiable scoreboard and blender_binary sBPFv3 market telemetry
- `POST https://surebets.fun/api/x402/game/blender-binary`: Paid x402 v2 live Solana mainnet sBPFv3 blender_binary BinaryMarket PDA inspector
- `POST https://surebets.fun/api/x402/game/surebets-live`: Paid x402 v2 live mathematical surebet scanner (sum(1/odds_i) < 1.0)
- `POST https://surebets.fun/api/x402/game/dutch-split`: Paid x402 v2 deterministic Dutching stake split, guaranteed bps, and Kelly sizing
- `POST https://surebets.fun/api/x402/game/ev-scanner`: Paid x402 v2 single-leg sharp-vs-soft positive-EV scanner

## Streamable HTTP MCP Tools (`https://surebets.fun/mcp`)

- `surebets_games_scoreboard`
- `surebets_blender_binary`
- `surebets_live_scan`
- `surebets_dutch_split`
- `surebets_ev_scanner`

## Payment & Access

Free scoreboard reads; paid scanners via x402 v2 PayAI USDC or prepaid packs at https://holosol.xyz/pricing.

## Quick Verification Probes

```bash
# Free status or catalog read
curl -sS https://surebets.fun/api/x402/games

# Inspect x402 v2 manifest
curl -sS https://surebets.fun/.well-known/x402.json

# List Streamable HTTP MCP tools
curl -sS -X POST https://surebets.fun/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'

# Inspect A2A v1.0.0 Agent Card
curl -sS https://surebets.fun/.well-known/agent-card.json
```
