---
name: torosol-wrap
description: Use when trading, quoting, or launching up-only Solana wrapper tokens on torosol.fun/wrap (62sN5ruW WrapVault, Fwd8W2RJ, SP12tWFx Sanctum stake pool, ETZVHjJs 1-tx atomic composer) via HTTP API, x402 v2 (/api/x402/wrap/trade, /api/x402/wrap/launch, /api/x402/game/wrap-forge), or Streamable HTTP MCP (https://torosol.fun/mcp).
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://torosol.fun/wrap
  mcp: https://torosol.fun/mcp
  x402: https://torosol.fun/.well-known/x402.json
---

# toroSOL `/wrap` Up-Only Solana Wrapper Launchpad

Use `https://torosol.fun/wrap` when an agent or developer wants live floor quotes, single-approval unsigned Solana transactions, or x402 v2 / MCP access to up-only wrapper tokens backed by Solana collateral (`toroSOL`, `tUSDC`, `xSOL`, `xTORO`, `xUSDC`).

## Live On-Chain Programs

- `SP12tWFxD9oJsVWNavTTBZvMbA6gkAmxtVgxdqvyvhY`: Sanctum SPL Stake Pool (`toroSOL` backing)
- `62sN5ruWpmEssLxmfwgvEPpsE9oAcUAhJgtWeDdNahHP`: Up-Only WrapVault program (`xSOL`, `xTORO`, `xUSDC`)
- `Fwd8W2RJ3ptGutucK1aTUYfe8iXj37WtjQBzUx7awF9K`: `tUSDC` Up-Only Wrapper Vault
- `ETZVHjJsKTN6xdByfuEmaNmxmYDzpp8LmiTzpNqX4AnQ`: 1-tx output-as-input atomic composer

Only query assets where `playableNow === true` from `GET https://torosol.fun/api/assets`.

## Free Discovery & Telemetry

```bash
# List live playable /wrap coins with live NAV floor and program authority
curl -sS https://torosol.fun/api/assets

# Real on-chain genesis-anchored price floor candles (0 synthetic pre-launch bars)
curl -sS "https://torosol.fun/api/candles?mint=9XNZc3f2j4eYSPPF5YYbZ8JuCXBgCpk1giSpAdWK5QB&resolution=1"

# x402 v2 manifest
curl -sS https://torosol.fun/.well-known/x402.json
```

## x402 v2 Paid Trade & Launch Endpoints (`$0.0001` USDC via PayAI Solana/Base)

- `POST https://torosol.fun/api/x402/wrap/trade`: live quote + single-approval unsigned `ETZVHjJs` transaction (`cook`, `unwrap`, or `crank`). Verifies payment before building and settles only after a valid unsigned transaction is built.
- `POST https://torosol.fun/api/x402/wrap/launch`: single-approval unsigned transaction to launch a new `0..99%` burn-tax up-only wrapper coin.
- `POST https://torosol.fun/api/x402/game/wrap-forge`: live floor, burn-tax, and quote telemetry across all playable `/wrap` coins.

## Streamable HTTP MCP (`https://torosol.fun/mcp`)

```bash
curl -sS -X POST https://torosol.fun/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

## Non-Custodial Guardrails

- All transaction endpoints return unsigned base64 transactions for local wallet signing. Never pass private keys over HTTP.
- Confirm `playableNow === true`, exact mint address, slippage, and fee disclosure before signing.
