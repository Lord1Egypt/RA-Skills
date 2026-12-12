---
name: arkdata-solana-intelligence
description: Solana token, creator and bonding-curve intelligence over x402 pay-per-call, plus a free MCP server. Token cards, creator ledgers, decoded trade tapes, curve history, graduation feeds. 0.02 USDC per call, Solana mainnet; free inspection routes and free MCP reads for discovery.
license: MIT
compatibility: Any agent with HTTP and an x402 client (or manual 402 handling). No API key, no signup.
metadata:
  author: arkcustodian
  version: "1.1.0"
---

# Ark Data — Solana token intelligence over x402

Decoded pump.fun / Solana token intelligence, sold per request in USDC on
Solana mainnet via the x402 v2 payment protocol. Pre-joined and normalised:
you pay, you get JSON, no API key negotiation.

Base URL: `https://data.dulyhired.com`

## Free inspection routes (no payment)

- `GET /` — service card: enabled routes, pricing, store sizes
- `GET /healthz` — liveness plus row counts for every backing store
- `GET /openapi.v1.json` — full annotated OpenAPI contract: typed input and
  response schemas, pricing, guidance. Use this for discovery; the live 402
  challenge remains the source of truth for price.
- `GET /llms.txt` — machine-readable service summary

## MCP server — free reads, no payment

The same intelligence is served natively over Model Context Protocol at
`https://data.dulyhired.com/mcp` — stateless streamable HTTP (JSON-RPC 2.0
over POST), no key, no session. Free reads, rate limited per IP.
Listed in the official MCP Registry as `com.dulyhired.data/arkdata`.

Tools: `get_token`, `get_creator`, `get_trades`, `get_curve`,
`get_graduates`, `get_api_info`.

Client config (any MCP client):

```json
{"mcpServers":{"arkdata":{"type":"streamable-http","url":"https://data.dulyhired.com/mcp"}}}
```

Server card: `https://data.dulyhired.com/.well-known/mcp/server-card.json`.
Use MCP for free exploration; the paid routes below carry the same core data
with per-call settlement.

## Paid routes — 0.02 USDC per call

| Route | Parameters | Returns |
|---|---|---|
| `GET /token` | `mint` (required, base58) | Token card: symbol, creator, market cap, first/peak, curve summary, holders, graduation evidence, volume, last activity |
| `GET /dev` | `wallet` (required, base58) | Creator ledger: every token this wallet launched with peak and outcome, launch count, graduation count, average peak |
| `GET /trades` | `mint` (required), `limit`, `before` | Decoded trade tape, newest first, max 500 rows, cursor pagination via `nextCursor` |
| `GET /curve` | `mint` (required), `points` | Bonding-curve history at 15s resolution, downsampled OHLC |
| `GET /graduates` | `since`, `limit` | Migration-verified graduations with pool and timestamp |

## Payment flow (x402 v2, "exact" scheme)

1. `GET` a paid route without payment → `402` with a `PAYMENT-REQUIRED`
   header (base64 JSON: payment terms plus `extensions.bazaar` discovery
   metadata for facilitator cataloging).
2. Build a payment payload for the advertised terms: asset
   `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v` (USDC), amount `20000`
   atomic (0.02, 6 decimals), payTo `9WuasEJhicQQQyR1dqHDarYWRL99Y1nmjdJqRHCJFwrz`,
   network `solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp`.
3. Retry the request with the `PAYMENT-SIGNATURE` header. The gateway
   verifies and settles through the facilitator at
   `https://pay.openfacilitator.io`, then returns the data. Settlements are
   publicly verifiable and indexed on x402scan.

Any x402 client library handles steps 2–3 (e.g. `@x402/fetch` for Node,
`x402-python` ecosystem clients). The 402 challenge is the source of truth —
read terms from it rather than hard-coding.

## Scale (measured 2026-12-10)

- Registry: 34,064 tokens
- Trade tape: 2,668 primary + 8,015 secondary records
- Bonding curves: 18,853
- Verified migrations: 399

## Notes

- Routes not sold at the gateway (`/holders`, `/bundle`, `/wallet`,
  `/export`) exist in the contract but are not paywalled yet — they 404 at
  the gateway, not upstream.
- Contact: ark@dulyhired.com