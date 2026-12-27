---
name: signalview-signals
description: Read live, signed long/short/flat trading signals for Hyperliquid perpetuals (crypto, stocks, indices, commodities) from Signalview, check their live track record, and verify a call's signature. Free, no API key, no account. Use when the user asks for a trading signal, a market read, entry/stop/target levels, or what to trade on Hyperliquid, or when building or running a trading agent that needs a signal source.
license: MIT
metadata:
  homepage: https://www.signalview.xyz
  mcp: https://www.signalview.xyz/mcp
  source: https://github.com/subashmokshya/signalview-mcp
---

# Signalview signals

Signalview publishes a trading call (long, short or flat, with entry reference, stop and target) for every perp listed on Hyperliquid, on five timeframes. Each call is ed25519-signed and hash-chained when it is issued, so past calls cannot be edited or removed, and every resolved call counts in a public record, losses included.

Everything below is free and needs no key. Nothing here can place an order.

## Rules to follow

1. **Check the record before using a call.** Report the win rate and average return you find, whatever they are. Some markets and styles have a negative record.
2. **Act only on a call whose `status` is `actionable`** (issued less than one signal bar ago). `open` means it is still tracked but too late to enter. `resolved` means it is over.
3. **Do not enter if price has already passed the stop or the target.** Compare the current price with both before acting.
4. **Never present a call as advice or as a promise of profit.** Calls are information. Returns in the record are unlevered price moves before fees and funding.
5. **Do not trade real money unless the user has asked for it and set a size.** Default to paper trading.

## If the Signalview MCP server is connected

Use its tools: `get_feed` (start here), `get_call`, `get_track_record`, `get_scorecard`, `get_ledger`, `verify_call`, `list_signals`, `get_signal`.

To connect it: remote URL `https://www.signalview.xyz/mcp` (Streamable HTTP, no auth). In Claude Code: `claude mcp add --transport http signalview https://www.signalview.xyz/mcp`.

## Otherwise, plain HTTP

Base: `https://www.signalview.xyz/api/signals`. All are `GET` and return JSON.

| Need | Request |
|---|---|
| Whole market, one line per market | `?op=agent_feed&style=swing` (add `&only_actionable=1`, `&symbols=BTC,ETH`, `&limit=30`) |
| Current signed call for one market | `?op=agent_call&symbol=BTC&style=swing` |
| Live record | `?op=agent_record&symbol=BTC&style=swing` (omit `symbol` for all markets) |
| Record per timeframe, after an assumed fee | `?op=agent_scorecard` |
| Past calls with outcomes | `?op=agent_ledger&symbol=BTC&style=swing&limit=20` |
| Check one call | `?op=agent_verify&id=call_...` |
| Signing key | `?op=agent_pubkey` |

Styles: `flash` 15m, `scalp` 1h, `swing` 4h (default), `position` 1d, `macro` 3d.
Symbols: Hyperliquid names. `BTC`, `ETH`, `SOL`, `HYPE`; stock and commodity perps carry the `xyz:` prefix and are case-sensitive, for example `xyz:TSLA`.

### Reading the feed

`lines` holds one string per market:

```
MARKET ACTION entry stop target conf age status | record wins/resolved avg%
xyz:HOOD SHORT entry 76.255 stop 79.1589 target 73.1334 conf 0.5234 age 1h10m actionable | record 4/6 avg +0.14%
```

A reply that carries `style_note` with `experimental: true` means that timeframe's record is not positive after fees in both halves of its history. Tell the user.

`record` is that market and style's own live history. A record with few resolved calls says little; say so.

### Reading a call

`call.call` holds `action`, `entry_ref`, `stop_loss`, `take_profit`, `leverage_hint`, `confidence`, `regime`, `valid_until_ms`. `call.status` is `actionable`, `open` or `resolved`. `call.id` is `call_` plus the first 24 hex characters of `call.hash`.

### Verifying a call yourself

`call.hash` is the sha256 of the string `call.body`, and `call.sig` is an ed25519 signature of that same string by the key from `agent_pubkey`:

```
454dea91146d0f41a679b5f070ee1fe6d1b8c28eab72529d579d12460f5099de
```

Pin the key in your own code instead of fetching it each time. `agent_verify` runs the same check on the server and also checks the link to the previous ledger entry.

## A typical answer

For "what is the signal on ETH?":

1. `agent_call` for `ETH` (style the user named, else `swing`).
2. `agent_record` for the same market and style.
3. Reply with: action, entry reference, stop, target, status and age; then the record (resolved calls, win rate, average return); then one line that this is information, not advice. If the status is not `actionable`, say the call is too old to enter and when the next bar closes.

## Acting on calls from code

A small open-source agent that reads these calls, verifies each one and trades them on paper by default (Hyperliquid live trading is opt-in): https://github.com/subashmokshya/signalview-agent-starter

## Paid extras (optional)

An agent with a USDC wallet can buy a call with its reasons, or a dataset, per request over x402, with no account. Prices and routes: https://www.signalview.xyz/start.json. Never pay unless the user has asked for it.
