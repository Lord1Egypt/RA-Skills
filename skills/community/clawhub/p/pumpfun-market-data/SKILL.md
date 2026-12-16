---
name: pumpfun-market-data
description: >-
  Read pump.fun market data from the pumpapi: live new-token, migration and trade
  events over a websocket, and per-token snapshots over HTTP. Use for watching
  launches, tracking a token's pool or curve state, computing market cap, or
  spotting dev/bundler concentration. Read-only - nothing here trades.
---

# pump.fun market data

> **What this skill is for.** Reading the market, not acting on it. Every call
> here is read-only: no wallet is touched, no key is required for the free
> streams, and nothing in this file authorises a trade.
>
> If the user wants to buy or sell, that is the `pumpfun-trade` skill — and it
> still needs their explicit instruction.

## Two ways in

| Source | Endpoint | Cost | Use for |
|---|---|---|---|
| Snapshot | `GET /api/token?mint=` | free, keyless | one token, right now |
| Stream | `wss://pumpfun.dulyhired.com/data` | see below | every launch and trade as it happens |

## Snapshot: `GET /api/token?mint=<mint>`

Keyless. Returns curve or pool state, the creator, and metadata for one mint.
Cheap to poll, but it is a snapshot — for anything time-sensitive use the stream.

Use it to answer "is this a real pump.fun token" before anything else: a 404
means it is not.

## Stream: the free part

New tokens and migrations need **no key, no wallet, no SOL**:

```js
const ws = new WebSocket("wss://pumpfun.dulyhired.com/data");
ws.onopen = () => {
  ws.send(JSON.stringify({ method: "subscribeNewToken" }));
  ws.send(JSON.stringify({ method: "subscribeMigration" }));
};
ws.onmessage = (e) => console.log(JSON.parse(e.data));
```

This is the cheapest way to watch the market without a funded wallet.

| method | cost | payload |
|---|---|---|
| `subscribeNewToken` | free | none |
| `subscribeMigration` | free | none |
| `subscribeTokenTrade` | metered, 0.01 SOL / 10k events | `keys: [mint]` |
| `subscribeAccountTrade` | metered, 0.01 SOL / 10k events | `keys: [wallet]` |

Trade streams are public; an API key is optional and only identifies the caller.

## Reading an event

```json
{"signature":"…","mint":"…pump","traderPublicKey":"…","txType":"create",
 "name":"Quantum Pepe","symbol":"QEPE","initialBuy":24170555.05,
 "solAmount":0.691,"marketCapSol":29.26,"vSolInBondingCurve":30.69,
 "vTokensInBondingCurve":1048829444.9,"pool":"pump"}
```

`txType` is `create`, `buy`, `sell` or `migrate`.

**Market cap is price × the token's own supply — not a fixed 1e9.** Create events
carry `tokenTotalSupply`, which is not always a billion. Post-graduation swaps
carry the pool's `baseSupply` plus `virtualQuoteReserves`, and the virtual
reserve is added to the quote reserve *before* pricing. Getting this wrong
produces confidently wrong numbers, so read `references/streams.md`.

A `create_stats` event follows each create once its slot closes — this is the
useful one for quality signals:

| field | meaning |
|---|---|
| `devPct` | share of supply bought by everyone in the creation block |
| `devSol` | SOL they spent |
| `devOwnPct` | what the creator still holds |
| `block0Pct` / `block0Tokens` | block-0 buying share |
| `bundlerPct` / `bundlerSol` | clusters of buys < 7 ms apart after that block taking > 15% of supply |
| `bundlerClusters` | how many such clusters |

## Limits — do not get banned

- **One connection.** Add mints to the same socket; do not open a socket per token.
- **≤ 200 subscribe messages per second.**
- **≤ 5000 addresses per message.**
- **≤ 20 sockets per IP.**
- Flooders are disconnected; bans expire every hour.

## References

- `references/streams.md` — event shapes, market-cap maths, subscription limits
