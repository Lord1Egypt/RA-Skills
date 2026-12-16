# Workflows

Concrete recipes. Every one of them assumes `PUMPFUN_TRADE_API_KEY` is set and
**stops before anything is submitted** unless the user has approved that trade.

## Quote a launch before touching it

```bash
curl -s "https://pumpfun.dulyhired.com/api/token?mint=<MINT>"
```

Keyless. Check the mint is real and see the curve or pool state. If this 404s,
the mint is not a pump.fun token — do not proceed.

## What would a trade cost?

```bash
curl -s -X POST "https://pumpfun.dulyhired.com/api/trade" \
  -H "content-type: application/json" \
  -H "x-api-key: $PUMPFUN_TRADE_API_KEY" \
  -d '{"action":"buy","mint":"<MINT>","amount":0.01,
       "denominatedInSol":true,"slippage":15,
       "priorityFee":0.0001,"pool":"auto","simulate":true}'
```

Read `route`, `feeLamports` and `err`. `err` non-null means it would fail.
Nothing was submitted.

With a client installed, the same thing is:

```bash
pumpfun-trade buy --mint <MINT> --amount 0.01     # simulate (default)
```

## Enter a position (only after explicit approval)

```bash
pumpfun-trade buy --mint <MINT> --amount 0.01 --send --client-order-id <UUID>
```

Compute the UUID once and keep it — it is what makes a retry safe.

## Exit a position

```bash
pumpfun-trade sell --mint <MINT> --percent 100 --send --client-order-id <UUID>
```

Partial exits use `--percent 50`. The server clamps an oversized sell to the real
balance, so a stale ledger cannot over-sell.

## Check whether you are actually in

```bash
pumpfun-trade balance --json      # real SOL from the chain
pumpfun-trade position --json     # local estimate from this client's history
```

`position` is a **local estimate**, not PnL and not the chain. If a send timed
out, `balance` is the ground truth and `position` may be stale.

## Recover from a timeout

1. Do **not** issue a new trade.
2. Re-send with the **same `clientOrderId`** — the server replays the stored
   result instead of trading twice.
3. If that id was never recorded, check `balance` before doing anything else.

## Sign locally instead of trusting the server

For the 0.5% path, ask the server to build and sign it yourself:

```bash
pumpfun-trade build --mint <MINT> --amount 0.01 --out tx.bin
```

Then sign `tx.bin` with your own keypair and submit it through your own RPC. The
fee is a plain transfer instruction you can decode first.

## Watch the market without trading

New tokens and migrations are free over the websocket — no key, no wallet:

```js
const ws = new WebSocket("wss://pumpfun.dulyhired.com/data");
ws.onopen = () => ws.send(JSON.stringify({ method: "subscribeNewToken" }));
ws.onmessage = (e) => console.log(JSON.parse(e.data));
```

Per-token and per-account **trade** streams are metered — see the
`pumpfun-market-data` skill.
