---
name: noflowers-fyi
description: Use when evaluating Elysium EVM chain 99901 NOFLOWERS games, Hyperliquid x Montra delta-neutral carry EV, mYIELD vault spreads, FeeSplitter keeper bounties, NGU monotonic-floor vaults, or quarter-Kelly allocations on https://noflowers.fyi via x402 v2, MCP, and A2A.
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://noflowers.fyi
  mcp: https://noflowers.fyi/mcp
  x402: https://noflowers.fyi/.well-known/x402.json
---

# noflowers.fyi (Elysium 99901 & Montra Verifiable x402 Games)

Live verifiable capital-allocation games on Elysium EVM (chain 99901), Montra Markets, and Hyperliquid perps covering carry mixtapes, mYIELD vaults, FeeSplitter keeper bounties, and NGU floor vaults.

## Key Endpoints

- `GET https://noflowers.fyi/api/x402/games`: Free live holosol.game.v1 scoreboard for all NOFLOWERS and Elysium 99901 games
- `POST https://noflowers.fyi/api/x402/game/carry-mixtape`: Paid x402 v2 Hyperliquid x Montra delta-neutral carry EV and net APR calculator
- `POST https://noflowers.fyi/api/x402/game/myield`: Paid x402 v2 Elysium 99901 mYIELD vault AUM and staking spread analyzer
- `POST https://noflowers.fyi/api/x402/game/fee-keeper`: Paid x402 v2 NOFLOWERS FeeSplitter push-bounty keeper evaluator
- `POST https://noflowers.fyi/api/x402/game/obsidian-arcade`: Paid x402 v2 unsigned ElysiumSpillman payment channel builder
- `POST https://noflowers.fyi/api/x402/game/ngu-evm`: Paid x402 v2 evaluator across live Elysium 99901 NGU monotonic-floor vaults
- `POST https://noflowers.fyi/api/x402/game/kelly-allocator`: Paid x402 v2 quarter-Kelly multi-game allocator

## Streamable HTTP MCP Tools (`https://noflowers.fyi/mcp`)

- `noflowers_games_scoreboard`
- `noflowers_carry_mixtape`
- `noflowers_myield`
- `noflowers_fee_keeper`
- `noflowers_obsidian_arcade`
- `noflowers_ngu_evm`
- `noflowers_kelly_allocator`

## Payment & Access

Free scoreboard reads; paid routes via x402 v2 PayAI USDC (Solana, Base, X Layer) or prepaid packs at https://holosol.xyz/pricing.

## Quick Verification Probes

```bash
# Free status or catalog read
curl -sS https://noflowers.fyi/api/x402/games

# Inspect x402 v2 manifest
curl -sS https://noflowers.fyi/.well-known/x402.json

# List Streamable HTTP MCP tools
curl -sS -X POST https://noflowers.fyi/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'

# Inspect A2A v1.0.0 Agent Card
curl -sS https://noflowers.fyi/.well-known/agent-card.json
```
