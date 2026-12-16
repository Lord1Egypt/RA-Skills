---
name: starswar-holosol
description: Use when analyzing live Solana mainnet Stars War last-bidder-wins FOMO3D rounds, early-key harmonic dividend ROI, claimable wallet dividends, or building non-custodial unsigned Solana V0 bid and toroSOL dual-yield combo transactions on https://starswar.holosol.xyz via x402 v2, MCP, and A2A.
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://starswar.holosol.xyz
  mcp: https://starswar.holosol.xyz/mcp
  x402: https://starswar.holosol.xyz/.well-known/x402.json
---

# starswar.holosol.xyz (Solana Mainnet Stars War FOMO3D & toroSOL Combos)

Live Solana mainnet Stars War program (Hbu4EByGc...) analytics and non-custodial unsigned V0 transaction builders for snipe bids, early-key harmonic dividends, dividend claims, and toroSOL LST dual-yield combos.

## Key Endpoints

- `GET https://starswar.holosol.xyz/api/x402/games`: Free live mainnet Stars War round pots, timers, and dividend benchmarks
- `POST https://starswar.holosol.xyz/api/x402/game/snipe-bid`: Paid ($0.0005 USDC x402 v2) snipe-window EV and unsigned V0 bid transaction
- `POST https://starswar.holosol.xyz/api/x402/game/buy-keys`: Paid ($0.0005 USDC x402 v2) early-key harmonic dividend ROI and multi-key buy tx
- `POST https://starswar.holosol.xyz/api/x402/game/claim-dividends`: Paid ($0.0004 USDC x402 v2) claimable wallet dividend inspector and claim tx
- `POST https://starswar.holosol.xyz/api/x402/game/torosol-combo`: Paid ($0.0006 USDC x402 v2) atomic toroSOL reserve + Stars War entry tx
- `POST https://starswar.holosol.xyz/api/x402/game/kelly-allocator`: Paid ($0.0005 USDC x402 v2) fractional-Kelly split across toroSOL and Stars War

## Streamable HTTP MCP Tools (`https://starswar.holosol.xyz/mcp`)

- `starswar_scoreboard`
- `starswar_snipe_bid`
- `starswar_buy_keys`
- `starswar_claim_dividends`
- `starswar_torosol_combo`
- `starswar_kelly_allocator`

## Payment & Access

Non-custodial unsigned Solana V0 txs; paid routes via x402 v2 PayAI USDC or prepaid packs at https://holosol.xyz/pricing.

## Quick Verification Probes

```bash
# Free status or catalog read
curl -sS https://starswar.holosol.xyz/api/x402/games

# Inspect x402 v2 manifest
curl -sS https://starswar.holosol.xyz/.well-known/x402.json

# List Streamable HTTP MCP tools
curl -sS -X POST https://starswar.holosol.xyz/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'

# Inspect A2A v1.0.0 Agent Card
curl -sS https://starswar.holosol.xyz/.well-known/agent-card.json
```
