---
name: wakinggames-zoo
description: Use when hatching free 10-locus Mendelian starter creatures, inspecting D1 arena leaderboards and lineage graphs, previewing breeding outcomes, or executing paid $0.01 x402 v2 arena duels and AI phenotype fusions on https://wakinggames.games via MCP and A2A.
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://wakinggames.games
  mcp: https://wakinggames.games/mcp
  x402: https://wakinggames.games/.well-known/x402.json
---

# wakinggames.games (Phenotyped Creature Hatchery & Mendelian Arena)

Cloudflare Worker + D1 phenotyped creature hatchery featuring verifiable 10-locus diploid Mendelian genetics, free starter eggs, deterministic 6-round arena duels, and x402 v2 breeding fusions.

## Key Endpoints

- `POST https://wakinggames.games/api/hatch`: Free 1-tap deterministic 10-locus Mendelian starter creature hatch persisted in D1
- `GET https://wakinggames.games/api/leaderboard`: Free live D1 creature arena leaderboard ranked by wins and derived stats
- `POST https://wakinggames.games/api/x402/duel`: Paid ($0.01 USDC x402 v2) verifiable 6-round arena duel updating D1 rankings
- `POST https://wakinggames.games/api/x402/breed`: Paid ($0.01 USDC x402 v2) Mendelian offspring fusion with AI phenotype traits

## Streamable HTTP MCP Tools (`https://wakinggames.games/mcp`)

- `zoo_hatch_starter`
- `zoo_leaderboard`
- `zoo_get_creature`
- `zoo_breed_preview`
- `zoo_duel_x402`
- `zoo_breed_x402`

## Payment & Access

Free starter eggs and previews; paid $0.01 duels and fusions via x402 v2 PayAI USDC or prepaid packs at https://holosol.xyz/pricing.

## Quick Verification Probes

```bash
# Free status or catalog read
curl -sS https://wakinggames.games/.well-known/x402.json

# Inspect x402 v2 manifest
curl -sS https://wakinggames.games/.well-known/x402.json

# List Streamable HTTP MCP tools
curl -sS -X POST https://wakinggames.games/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'

# Inspect A2A v1.0.0 Agent Card
curl -sS https://wakinggames.games/.well-known/agent-card.json
```
