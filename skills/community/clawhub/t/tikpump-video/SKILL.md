---
name: tikpump-video
description: Use when reading the live 9:16 Solana launch and Crystal Plum AI trend clip feed on https://tikpump.video, ranking d1/d2/d3 trend velocity derivatives ($0.001 x402 v2), synthesizing 9:16 clip cards ($0.01 x402 v2), or fetching unsigned Solana Actions v2.4 launch Blinks via MCP and A2A.
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://tikpump.video
  mcp: https://tikpump.video/mcp
  x402: https://tikpump.video/.well-known/x402.json
---

# tikpump.video (Live 9:16 Solana Launch & AI Trend Clip Feed)

Vertical 9:16 live feed combining Solana launches, Crystal Plum R2 AI trend clips, d1/d2/d3 trend velocity analytics, SVG clip-card synthesis, and non-custodial Solana Actions v2.4 Blinks.

## Key Endpoints

- `GET https://tikpump.video/api/feed`: Free live vertical feed of active Solana launches and R2 AI trend clips
- `POST https://tikpump.video/api/x402/trends-velocity`: Paid ($0.001 USDC x402 v2) d1 velocity, d2 acceleration, d3 jerk, and inflection ranker
- `POST https://tikpump.video/api/x402/clip-card`: Paid ($0.01 USDC x402 v2) 9:16 SVG vertical clip card, art prompt, and launch metadata generator
- `GET https://tikpump.video/actions.json`: Solana Actions v2.4 manifest for 1-tap unsigned launch and swap Blinks

## Streamable HTTP MCP Tools (`https://tikpump.video/mcp`)

- `tikpump_feed_live`
- `tikpump_trends_velocity`
- `tikpump_clip_card`
- `tikpump_launch_blink`

## Payment & Access

Free live feed reads; paid x402 v2 PayAI USDC ($0.001 velocity / $0.01 clip card) or prepaid packs at https://holosol.xyz/pricing.

## Quick Verification Probes

```bash
# Free status or catalog read
curl -sS https://tikpump.video/.well-known/x402.json

# Inspect x402 v2 manifest
curl -sS https://tikpump.video/.well-known/x402.json

# List Streamable HTTP MCP tools
curl -sS -X POST https://tikpump.video/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'

# Inspect A2A v1.0.0 Agent Card
curl -sS https://tikpump.video/.well-known/agent-card.json
```
