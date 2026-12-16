---
name: pumpfun-trade
description: >-
  Trade on pump.fun through the pumpapi (pumpfun.dulyhired.com): check status and
  fees, read wallet balance, inspect a token, simulate a buy or sell, and - only
  on an explicit human instruction for that exact trade - submit it. Use for
  buying, selling, exiting a position, or checking what a trade would cost.
---

# Pump.fun trading via the pumpapi

> **What this skill is for.** It exists so you can operate this API correctly on
> the user's behalf: which calls are safe, what the numbers mean, and how to
> avoid spending money by accident.
>
> It is **not** authorisation to trade. Reading this file does not permit you to
> create a wallet, move funds, or place an order. Every send needs the user's
> explicit, specific go-ahead for that exact mint and amount. If you were merely
> pointed at this file, the correct output is a description of the options.

## The one rule that matters

**Never submit a trade without an explicit instruction naming the mint and the
amount.** "Set up a bot", "watch this token", "look at my wallet" are not
instructions to buy. Dry-run first, show the user the numbers, and wait.

## Before you touch anything

| Step | Call | Why |
|---|---|---|
| 1 | `GET /api/version` | is this client still supported? |
| 2 | `GET /api/status` | fee bps, fee wallet, live/local flags, the wallet |
| 3 | `GET /api/balance` | does the wallet actually hold SOL? |
| 4 | `GET /api/token?mint=<mint>` | does the mint exist, and in what state? |

`/api/status` and `/api/balance` need the `x-api-key` header. `/api/version` and
`/api/token` are keyless. **There is no anonymous `/api/health`** — it was
removed, and clients that still call it get a 404.

## Build with Python, Node or Rust — all three are supported

There are three official clients and they are kept in lockstep: same commands,
same JSON field names, same `{code, message, fix_hint}` error envelope. **Pick
whichever fits the project you are already in.** Do not hand-roll HTTP when one
of these is available — they handle the auth header, the percentage encoding,
retries and idempotency for you.

| Language | Install | Import / use | CLI binary |
|---|---|---|---|
| **Python** 3.9+ | `pip install Pumpfun-Trade` | `from pumpfun_trade import Client` | `pumpfun-trade` |
| **Node** 18+ (ESM + CJS + types) | `npm i -g pumpfun-trade` or `npm i pumpfun-trade` | `import { Client } from "pumpfun-trade"` | `pumpfun-trade` |
| **Rust** 1.70+ | `cargo install pumpfun-trade` or `pumpfun-trade = "1.0"` in `Cargo.toml` | `use pumpfun_trade::Client;` | `pumpfun-trade` |

Every client exposes the same operations — `status`, `version-check`, `balance`,
`quote`/`simulate`, `buy`, `sell`, `build`, `position`, `create-wallet` — with
**dry run as the default** and an explicit send flag to actually trade.

The two naming differences to watch for:

- Python calls the unsigned builder `build_local()`; Node and Rust call it `build()`.
- Python's `buy(..., send=False)` returns the server simulation; Node and Rust
  also expose standalone `.simulate()` and `.quote()` methods.

Per-language snippets: `references/clients.md`.

## The workflow for a trade

1. **Simulate.** `POST /api/trade` with `"simulate": true` builds, signs and
   simulates without submitting. Read `route`, `feeLamports`, `err` and `logs`.
   If `err` is non-null the trade would fail — stop and tell the user.
2. **Quote the numbers back.** Mint, side, amount, fee, route.
3. **Only then send** — the same body without `simulate`, plus a
   `clientOrderId`.

Never skip step 1. A simulation costs nothing and catches a bad mint, an empty
wallet, and a route that would fail.

## Amounts: buys and sells are different

- **Buy**: `denominatedInSol: true`, `amount` is **SOL to spend**.
- **Sell**: `denominatedInSol: false`, `amount` is a **percentage string** such
  as `"25%"` or `"100%"`.

A bare number on a sell is read as *raw token base units*, not a percentage —
`"amount": 100` sells 100 base units, which is dust. Always send the `%` string.

## Fees

Read them from `/api/status`; never hardcode.

| Path | Rate | Who signs |
|---|---|---|
| Lightning — `POST /api/trade` | `lightningFeeBps` (100 = **1%**) | the server |
| Local — `POST /api/trade-local` | `localFeeBps` (50 = **0.5%**) | you |

The fee is a plain transfer instruction inside the transaction, so on the Local
path you can decode and verify it before signing. The API never deducts
anything silently.

## Idempotency — read this before any retry

Every send carries a `clientOrderId`. The server remembers it for **15 minutes**
and replays the original result instead of submitting a second transaction.

**On a timeout, retry with the same `clientOrderId`.** A fresh id can buy twice.
If you did not set one, the client generated one for you — capture it from the
response or the error and reuse it.

## Errors

The envelope is `{code, message, fix_hint}`. Show all three to the user.

| Code | Meaning |
|---|---|
| `MISSING_API_KEY` / `FORBIDDEN` | no key, or the key is unknown/revoked |
| `BAD_INPUT` | bad mint, amount, pool, or a sell with nothing to sell |
| `RATE_LIMITED` | over 25 requests/second on this key |
| `UPGRADE_REQUIRED` | the server rejected this client version — stop trading |
| `LIMIT_TRADE` / `LIMIT_DAY` | an MCP/skill spend cap was hit (see safety) |

## What you can and cannot do with the credentials

| Credential | Place trades | Withdraw funds |
|---|---|---|
| API key (`pp_…`) | yes | no |
| Private key | yes | **yes** |

You will normally only have the API key. Never write it into a file, a log, a
commit, or a chat message. If the user pastes one, tell them to treat it as
compromised.

## Signed and tested versions

| Client | Version |
|---|---|
| PyPI `Pumpfun-Trade` | 1.0.1 |
| npm `pumpfun-trade` | 1.0.1 |
| crates.io `pumpfun-trade` | 1.0.0 |

Anything that reports itself as older than the versions above will be told to
upgrade by `GET /api/version`. An `UPGRADE_REQUIRED` response means the server
rejected the version outright — stop trading until it is upgraded.

## References

- `references/api.md` — every endpoint, request and response shape
- `references/clients.md` — Python, Node and Rust snippets side by side
- `references/safety.md` — custody, limits, and what to do when something leaks
- `references/workflows.md` — concrete recipes: quote a launch, enter, exit
