# Live events on Solana

Use a stream when the user wants events as they happen. For one answer, use a normal request. Streams need PRO or higher.

The full machine-readable list of channels, frames and webhook events is `https://madeonsol.com/api/v1/asyncapi.json` (free, no key).

## Contents

- [Connect](#connect)
- [Channels](#channels)
- [Streams for ULTRA and higher](#streams-for-ultra-and-higher)
- [Duplicates and reconnecting](#duplicates-and-reconnecting)
- [Webhooks](#webhooks)

## Connect

1. Ask the user first: the first call creates a token on the account. `POST /api/v1/stream/token` returns `token` and `ws_url`. It is the same token on every call and does not expire while the plan is active. Do not send `{"rotate": true}` unless the user asks, because that replaces the token for all of the user's programs.
2. Connect to `wss://madeonsol.com/ws/v1/stream` with the header `Authorization: Bearer <token>`. The API key itself is not accepted here. Use a client that can set headers, so that the token never appears in an address.
3. Subscribe. Nothing arrives before that:

```json
{"type": "subscribe", "channels": ["token:prices"], "filters": {"mints": ["EXAMPLE_MINT"]}}
```

| Plan | Connections | Named subscriptions per connection | Tokens per connection on channels with a required filter |
|---|---|---|---|
| PRO | 2 | 5 | 25 |
| ULTRA | 5 | 10 | 100 |
| BUSINESS | 15 | 20 | 250 |

A subscription above the token limit is refused, not shortened.

## Channels

| Channel | Plan | What arrives |
|---|---|---|
| `kol:trades` | PRO | Trades of tracked KOLs |
| `kol:first_touches` | PRO | First KOL purchase of a token |
| `deployer:alerts` | PRO | Launches and graduations by tracked deployers |
| `token:graduations` | PRO | Pump.fun graduations |
| `token:surges` | PRO | New tokens that rise fast and quiet tokens that trade again |
| `token:bundles` | PRO | New groups of wallets that buy together, and their exits |
| `token:locks` | PRO | New lock and vesting contracts |
| `token:fee_claims` | PRO | Pump.fun fee payouts and claims |
| `token:prices` | PRO | Price updates, at most one per token per 250 ms. Requires `filters.mints` |
| `token:trades` | PRO | Every stored trade of chosen tokens. Requires `filters.mints` |
| `token:candles` | PRO | Finished 1-minute candles. Requires `filters.mints` |
| `token:holders_top` | PRO | Largest holders of chosen tokens. Requires `filters.mints` |
| `token:risk` | PRO | Changes in risk inputs, not in the score. Requires `filters.mints` |
| `wallet:scores` | PRO | Changes in deployer tier or KOL state. Requires `filters.wallets` |
| `position:warnings` | PRO | Warnings about tokens the user holds: bundle exits, KOL sales, unlocks and developer sales. Liquidity removals need ULTRA. Requires `filters.mints` or, for Robinhood Chain, `filters.addresses` |
| `kol:coordination` | PRO | Results of the user's own coordination rules |
| `copytrade:signals` | PRO | Results of the user's own copy-trade rules |
| `price_alert:events` | PRO | Results of the user's own price alerts |
| `wallet_tracker:events` | ULTRA | Activity of wallets on the user's watchlist |
| `sniper:deploys` | ULTRA | Deploys seen early, not proof that they succeeded |

## Streams for ULTRA and higher

- **All DEX trades:** `wss://madeonsol.com/ws/v1/dex-stream`. It subscribes with filters instead of channel names. The answer of the token request has the address in `dex_ws_url`. It also carries `dev:activity`, which reports developer sales, purchases and token transfers. A transfer is not a sale.
- **Early observations:** the address is in `early_ws_url` when the plan has it. These are instructions seen before the result is known. Never report one as a completed trade or launch. Read https://madeonsol.com/docs/shredprism-stream.md before you use it.

## Duplicates and reconnecting

- An event can arrive twice. Drop repeats by `id`.
- Gaps in `seq` are normal and do not mean lost events. `seq` starts again when `instance` changes.
- Price updates have no `id` or `seq`. After a reconnect you get the current price, not the missed ones.
- To resume, send the position of the last frame you finished (`ts` is in epoch milliseconds):

```json
{"type": "subscribe", "channels": ["kol:trades"], "resume": {"instance": "INSTANCE_ID", "seq": 1200, "ts": 1767268800000}}
```

- The server sends `replay_start`, the missed frames and `replay_end`. Recovery from storage goes back 60 minutes at most.
- `replay_end` with `complete: true`: save `last_seq` and `last_ts` as the new position.
- `complete: false` and `retryable: true`: keep the old position and resume again after `retry_after_ms`. If the answer has `resume_ts_hint`, use that value as `ts`. Without it, repeat the old position. Stop after 5 attempts and tell the user.
- `complete: false` without `retryable`: the gap is final. Save `last_seq` and `last_ts` as the new position and tell the user which period is missing.

## Webhooks

A webhook sends events to an HTTPS address of the user. Creating one changes the account and sends data to that address, so ask first and repeat the address back to the user.

`POST /api/v1/webhooks` needs PRO. PRO can have 3 webhooks, ULTRA 10 and BUSINESS 30.

- Solana events: `kol:trade`, `kol:coordination`, `deployer:alert`, `deployer:bond`, `wallet_tracker:event`, `token:surge`, `token:revival`, `dev:activity`, and `sniper:deploy` (ULTRA).
- The answer shows the signing secret once. Let the user store it. Do not repeat it in the chat.
- To verify a delivery, compute the HMAC-SHA256 of `<X-MadeOnSol-Timestamp>.<raw body>` with the secret and compare the hex result with `X-MadeOnSol-Signature`.
- A failed delivery is tried 4 times in total. After 10 failures in a row the webhook is switched off.
