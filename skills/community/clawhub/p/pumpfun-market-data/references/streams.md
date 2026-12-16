# Stream reference

Endpoint: `wss://pumpfun.dulyhired.com/data`

Events are pushed as the transaction is processed, with no batching. Commitment
is `processed`, so an event can precede confirmation and very rarely be
reorganised away — treat a stream event as "seen", not "final".

## Subscriptions

| method | cost | payload |
|---|---|---|
| `subscribeNewToken` | free | none |
| `subscribeMigration` | free | none |
| `subscribeTokenTrade` | 0.01 SOL / 10k events | `keys: ["<mint>", …]` |
| `subscribeAccountTrade` | 0.01 SOL / 10k events | `keys: ["<wallet>", …]` |

Unsubscribe with `unsubscribeNewToken`, `unsubscribeTokenTrade`,
`unsubscribeAccountTrade` on the same connection.

New-token and migration streams need no key and cost nothing. Trade streams are
public too; an API key is optional and only identifies the caller.

## Limits

- **One connection.** Send new addresses to the existing socket instead of
  reconnecting — you can hold practically unlimited subscriptions on one socket.
- **≤ 200 subscribe messages per second.**
- **≤ 5000 addresses per message.**
- **≤ 20 sockets per IP.**
- Flooders are disconnected. Bans expire every hour, so a fixed client can retry.

## Event shape

```json
{
  "signature": "5x…",
  "mint": "…pump",
  "traderPublicKey": "…",
  "txType": "create",
  "name": "Quantum Pepe",
  "symbol": "QEPE",
  "initialBuy": 24170555.05,
  "solAmount": 0.691,
  "marketCapSol": 29.26,
  "vSolInBondingCurve": 30.69,
  "vTokensInBondingCurve": 1048829444.9,
  "pool": "pump"
}
```

`txType` ∈ {`create`, `buy`, `sell`, `migrate`}.

- Trade events add `tokenAmount` and `solAmount`.
- Create and migrate events also carry `quoteMint` and `isSolQuote`. `isSolQuote`
  is true for SOL, wSOL and the Token-2022 native mint, false for coins paired
  with any other quote asset.

## Market cap — where people go wrong

**Market cap is price × the token's own supply.** The supply is not always 1e9.

- **Create events** carry `tokenTotalSupply`. Use it.
- **Post-graduation swaps** carry the pool's `baseSupply` plus
  `virtualQuoteReserves`, and the virtual reserve is **added to the quote reserve
  before pricing**:

```
effective_quote = pool.quote_reserve + pool.virtual_quote_reserves
price           = effective_quote / base_reserve
market_cap      = price * base_supply
```

That virtual reserve is a signed value and is commonly negative on PumpSwap v2,
because protocol and creator fees wait in the vault and are subtracted there.
Treating it as zero silently misprices every graduated coin.

## `create_stats`

Emitted once per create, after the creation slot closes:

```json
{"txType":"create_stats","mint":"…","slot":123,
 "devPct":4.2,"devSol":1.8,"devOwnPct":3.9,
 "block0Pct":11.4,"block0Tokens":114000000,
 "bundlerPct":0,"bundlerSol":0,"bundlerClusters":0}
```

| field | meaning |
|---|---|
| `devPct` | share of the fixed 1e9 supply bought by everyone in the creation block |
| `devSol` | SOL those purchases spent |
| `devOwnPct` | what the creator still holds |
| `block0Pct` / `block0Tokens` | block-0 buying share of supply |
| `bundlerPct` / `bundlerSol` | buys arriving < 7 ms apart after that block, totalling > 15% of supply |
| `bundlerClusters` | number of such clusters |

A **second** `create_stats` is emitted when the bundler window closes, so expect
up to two per mint. Compare `bundlerClusters` across the two to see the final
picture rather than acting on the first.

## Practical notes

- Keep a set of mints you already subscribed to; re-sending an address is
  harmless but wasteful.
- Reconnect with backoff. Disconnects happen on network blips and server
  rebalancing.
- Do not open a socket per token. It is the fastest way to get banned, and the
  ban applies per IP, not per process.
