# Live events on Robinhood Chain

Use a stream when the user wants events as they happen. For one answer, use a normal request. Streams need PRO or higher.

The connection, token and limits are shared with the Solana channels.

The full machine-readable list of channels, frames and webhook events is `https://madeonsol.com/api/v1/asyncapi.json` (free, no key).

## Contents

- [Connect](#connect)
- [Channels](#channels)
- [Using the events](#using-the-events)
- [Duplicates and reconnecting](#duplicates-and-reconnecting)
- [Webhooks](#webhooks)

## Connect

1. Ask the user first: the first call creates a token on the account. `POST /api/v1/stream/token` returns `token` and `ws_url`. It is the same token on every call and does not expire while the plan is active. Do not send `{"rotate": true}` unless the user asks, because that replaces the token for all of the user's programs.
2. Connect to `wss://madeonsol.com/ws/v1/stream` with the header `Authorization: Bearer <token>`. The API key itself is not accepted here. Use a client that can set headers, so that the token never appears in an address.
3. Subscribe. Nothing arrives before that:

```json
{"type": "subscribe", "channels": ["rhc:token_prices"], "filters": {"addresses": ["0x0000000000000000000000000000000000000001"]}}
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
| `rhc:kol_trades` | PRO | Trades of tracked KOLs |
| `rhc:kol:first_touches` | PRO | First KOL purchase of a token |
| `rhc:token_bundles` | PRO | New groups of wallets that buy together, and their exits |
| `rhc:token_locks` | PRO | New lock and vesting contracts |
| `rhc:token_prices` | PRO | Price updates, at most one per token per 250 ms. Requires `filters.addresses` |
| `rhc:token_candles` | PRO | Finished 1-minute candles. Requires `filters.addresses` |
| `rhc:token_risk` | PRO | A new risk verdict, with score, when a recheck gives another result. Requires `filters.addresses` |
| `rhc:token_holders` | PRO | Holder changes of chosen tokens. Requires `filters.addresses` |
| `rhc:wallet_scores` | PRO | Changes in deployer tier. Requires `filters.wallets` |
| `position:warnings` | PRO | Warnings about tokens the user holds: bundle exits, KOL sales, unlocks and developer sales. Liquidity removals need ULTRA. Use `filters.addresses` for this chain |
| `rhc:kol:coordination` | PRO | Results of the user's own coordination rules |
| `rhc:copytrade:signals` | PRO | Results of the user's own copy-trade rules |
| `rhc:price_alert:events` | PRO | Results of the user's own price alerts |
| `rhc:dex_trades` | ULTRA | DEX trades of identified tokens |
| `rhc:dex_trades_unattributed` | ULTRA | Swaps in pools where neither side could be identified as the token |
| `rhc:new_tokens` | ULTRA | New token launches |
| `rhc:lp_events` | ULTRA | Liquidity added and removed, and new pools |
| `rhc:dev_activity` | ULTRA | Purchases and sales by token developers |

## Using the events

- In `rhc:token_prices`, read `quality`. Act only on `fresh`. `stale` and `unreliable` are not current prices.
- `rhc:dev_activity` never reports transfers. No event does not mean that the developer kept the tokens.
- `rhc:token_risk` is not a live check. Days or weeks can pass between two checks of a token. Read `checked_at` and `previous_checked_at`, and use the risk request for a current answer.
- For all trades on the chain, subscribe to `rhc:dex_trades` and `rhc:dex_trades_unattributed`. They never overlap.
- A KOL trade arrives on both `rhc:kol_trades` and `rhc:dex_trades`, with a different `id`. To count it once, compare `tx_hash` and `log_index`.
- `rhc:dex_trades` is on the normal address `/ws/v1/stream`. The separate DEX stream address is for Solana only.

## Duplicates and reconnecting

- An event can arrive twice. Drop repeats by `id`.
- Gaps in `seq` are normal and do not mean lost events. `seq` starts again when `instance` changes.
- Price updates have no `id` or `seq`. After a reconnect you get the current price, not the missed ones.
- To resume, send the position of the last frame you finished (`ts` is in epoch milliseconds):

```json
{"type": "subscribe", "channels": ["rhc:kol_trades"], "resume": {"instance": "INSTANCE_ID", "seq": 1200, "ts": 1767268800000}}
```

- The server sends `replay_start`, the missed frames and `replay_end`. Recovery from storage goes back 60 minutes at most, and 10 minutes for `rhc:dex_trades`.
- `replay_end` with `complete: true`: save `last_seq` and `last_ts` as the new position.
- `complete: false` and `retryable: true`: keep the old position and resume again after `retry_after_ms`. If the answer has `resume_ts_hint`, use that value as `ts`. Without it, repeat the old position. Stop after 5 attempts and tell the user.
- `complete: false` without `retryable`: the gap is final. Save `last_seq` and `last_ts` as the new position and tell the user which period is missing.

## Webhooks

A webhook sends events to an HTTPS address of the user. Creating one changes the account and sends data to that address, so ask first and repeat the address back to the user.

`POST /api/v1/webhooks` needs PRO. PRO can have 3 webhooks, ULTRA 10 and BUSINESS 30.

- Robinhood Chain events: `rhc:kol_trade` and `rhc:dev_activity`. The second one reports purchases and sales by developers, never transfers. The full DEX trade feed is not available as a webhook.
- The answer shows the signing secret once. Let the user store it. Do not repeat it in the chat.
- To verify a delivery, compute the HMAC-SHA256 of `<X-MadeOnSol-Timestamp>.<raw body>` with the secret and compare the hex result with `X-MadeOnSol-Signature`.
- A failed delivery is tried 4 times in total. After 10 failures in a row the webhook is switched off.
