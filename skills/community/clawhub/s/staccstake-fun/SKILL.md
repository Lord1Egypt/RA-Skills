---
name: staccstake-fun
description: Use when reading live Solana mainnet toroSOL and stacSOL Sanctum SP12tWFx StakePool telemetry, building 0% direct NAV toroSOL mint Blinks, or computing deterministic stake-carry Kelly sizing on https://staccstake.fun via x402 v2, MCP, A2A, and Solana Actions v2.4.
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://staccstake.fun
  mcp: https://staccstake.fun/mcp
  x402: https://staccstake.fun/.well-known/x402.json
---

# staccstake.fun (Unified toroSOL & stacSOL Staking Hub)

Unified Solana staking and up-only LST hub combining live toroSOL NAV floor telemetry, stacSOL Sanctum SP12tWFx StakePool metrics, 0% NAV mint Blinks, and x402 v2 stake-carry analytics.

## Key Endpoints

- `GET https://staccstake.fun/api/x402/games`: Free holosol.game.v1 scoreboard exposing live verifiable staking carry metrics
- `POST https://staccstake.fun/api/x402/stake-carry`: Paid ($0.0005 USDC x402 v2) deterministic carry comparison across native SOL, toroSOL, and stacSOL
- `GET https://staccstake.fun/actions.json`: Solana Actions v2.4 manifest for non-custodial 0% direct NAV toroSOL minting
- `GET https://staccstake.fun/api/actions/torosol-mint`: Unsigned Solana Actions v2.4 Blink builder for Sanctum SP12tWFx toroSOL mints

## Streamable HTTP MCP Tools (`https://staccstake.fun/mcp`)

- `staccstake_live_telemetry`
- `staccstake_games_scoreboard`
- `staccstake_torosol_mint_blink`
- `staccstake_stake_carry`

## Payment & Access

Non-custodial unsigned Solana transactions; paid analytics via $0.0005 x402 v2 PayAI USDC or prepaid packs at https://holosol.xyz/pricing.

## Quick Verification Probes

```bash
# Free status or catalog read
curl -sS https://staccstake.fun/api/x402/games

# Inspect x402 v2 manifest
curl -sS https://staccstake.fun/.well-known/x402.json

# List Streamable HTTP MCP tools
curl -sS -X POST https://staccstake.fun/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'

# Inspect A2A v1.0.0 Agent Card
curl -sS https://staccstake.fun/.well-known/agent-card.json
```
