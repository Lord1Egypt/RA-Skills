---
name: gameception-games
description: Use when querying or playing the unified Games-Inside-Games verifiable meta-arena on https://gameception.games aggregating Wave 0 immutable EVM and Solana contracts, Qwencoin QWork/1 mining games, and Holosol atomic combos over x402 v2, MCP, and A2A.
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://gameception.games
  mcp: https://gameception.games/mcp
  x402: https://gameception.games/.well-known/x402.json
---

# gameception.games (Games-Inside-Games Verifiable Meta-Arena)

Unified Games-Inside-Games verifiable meta-arena aggregating Wave 0 immutable contracts, Qwencoin QWork/1 PoW and inference arbitrage games, and Holosol cross-game atomic combos.

## Key Endpoints

- `GET https://gameception.games/api/x402/games`: Free live aggregated EV bps and chain scoreboard across Wave 0, Qwencoin, and Holosol Combos
- `POST https://gameception.games/api/x402/game/meta-allocator`: Paid x402 v2 quarter-Kelly capital allocator across positive-EV verifiable games
- `POST https://gameception.games/api/x402/game/wave0-proxy`: Paid x402 v2 evaluator for live Wave 0 immutable EVM and Solana contracts
- `POST https://gameception.games/api/x402/game/qwencoin-proxy`: Paid x402 v2 evaluator for Qwencoin QWork/1 and inference arbitrage games
- `POST https://gameception.games/api/x402/game/combo-quote`: Paid x402 v2 atomic cross-game Solana and DeFi intercomposition quote

## Streamable HTTP MCP Tools (`https://gameception.games/mcp`)

- `gameception_scoreboard`
- `gameception_meta_allocator`
- `gameception_wave0_eval`
- `gameception_qwencoin_eval`
- `gameception_combo_quote`

## Payment & Access

Pay per call via x402 v2 PayAI USDC (Solana, Base, X Layer) or unlock prepaid credit packs at https://holosol.xyz/pricing.

## Quick Verification Probes

```bash
# Free status or catalog read
curl -sS https://gameception.games/api/x402/games

# Inspect x402 v2 manifest
curl -sS https://gameception.games/.well-known/x402.json

# List Streamable HTTP MCP tools
curl -sS -X POST https://gameception.games/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'

# Inspect A2A v1.0.0 Agent Card
curl -sS https://gameception.games/.well-known/agent-card.json
```
