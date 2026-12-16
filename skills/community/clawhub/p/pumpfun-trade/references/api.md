# pumpapi — endpoint contract

Base URL: `https://pumpfun.dulyhired.com` (override with `PUMPFUN_TRADE_API_URL`).

## Authentication

Send the API key as the **`x-api-key`** header. The service also accepts
`?api-key=` and an `api-key` field in the JSON body.

**`Authorization: Bearer` is not read.** A client sending only that header gets
`403 {"error":"missing api key"}` even with a valid key.

## Endpoints

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/api/status` | **yes** | fee bps, fee wallet, live/local flags, caller wallet, trade count |
| GET | `/api/version?client=&version=` | no | client version policy |
| GET | `/api/balance` | yes | SOL behind the API key |
| GET | `/api/usage` | yes | per-caller counters (builds, trades, data messages, fees) |
| GET | `/api/token?mint=` | no | public token snapshot: curve/pool state, creator, metadata |
| GET | `/api/create-wallet` | no | mint a wallet + API key (returns the private key once) |
| POST | `/api/trade` | yes | Lightning: the server signs and sends |
| POST | `/api/trade-local` | yes | returns an **unsigned** transaction |
| WS | `/data` | mixed | new tokens + migrations free; trade streams metered |

There is no `/api/health`. Every endpoint above is live as of this contract.

Rate limit: **25 requests/second per key**, then `429` with `Retry-After`.

## `GET /api/status`

```json
{
  "ok": true, "version": 1, "uptimeSec": 60421,
  "liveSend": true, "localApi": true, "jito": false, "publicStreams": true,
  "feeWallet": "<base58>", "localFeeBps": 50, "lightningFeeBps": 100,
  "rateLimitPerSec": 25, "wallet": "<caller wallet>", "trades": 0
}
```

`localFeeBps: 50` is 0.5%; `lightningFeeBps: 100` is 1%. Use these values, never
a constant in your code.

## `GET /api/version`

```json
{"status":"OK","message":null,"fix_hint":null,"latest":"1.0.0","minimum":null,
 "api_version":1,"client":"pumpfun-trade","client_version":"1.0.0",
 "update_command":"pip install -U Pumpfun-Trade"}
```

`status` is one of `OK`, `UPDATE_RECOMMENDED`, `DEPRECATED`, `UPGRADE_REQUIRED`.
Only `UPGRADE_REQUIRED` means "stop trading". A cached upgrade notice should warn,
not block — the server enforces it with `426` on the trade itself.

## `POST /api/trade`

```json
{
  "action": "buy",
  "mint": "<mint>",
  "amount": 0.05,
  "denominatedInSol": true,
  "slippage": 10,
  "priorityFee": 0.0001,
  "pool": "auto",
  "clientOrderId": "<uuid>",
  "simulate": false
}
```

| Field | Notes |
|---|---|
| `action` | `buy`, `sell`, `create`, `collectCreatorFee` |
| `amount` | SOL for buys. For sells: `"25%"` (string) or a raw token amount |
| `denominatedInSol` | `true` for buys; `false` for sells |
| `slippage` | percent, 0-100 |
| `priorityFee` | SOL |
| `pool` | `pump`, `pump-amm`, `auto` |
| `simulate` | `true` = build + simulate, submit nothing |
| `clientOrderId` | idempotency key, remembered 15 minutes |
| `skipPreflight` | default `true` |

**Responses**

Live: `{"signature","explorer","route","feeLamports","txVersion","clientOrderId"}`
Simulated: `{"simulated":true,"err":null,"logs":[...],"route":"pump","feeLamports":"5000","txVersion":0}`

`err` non-null means the transaction would fail on chain — do not send it.

Replaying a `clientOrderId` returns the stored result with
`"idempotentReplay": true` instead of submitting again.

## `POST /api/trade-local`

Same body. The response is `application/octet-stream`: the raw bytes of a
serialized transaction with an **empty signature slot**. Headers:

| Header | Meaning |
|---|---|
| `x-route` | `pump` or `pump-amm` |
| `x-tx-version` | `0` for a v0/legacy message, `1` for the v1 envelope |

You sign it and submit it through your own RPC. The server never signs here.

Send an array body (1-5 items) to receive a JSON array of base58 transactions
instead. The transaction carries a recent blockhash and expires — sign promptly
or rebuild.

## Errors

```json
{"code":"FORBIDDEN","message":"missing api key","fix_hint":"check the x-api-key header","error":"missing api key"}
```

`error` is a legacy alias of `message`. `426` returns a version body instead:
`{status, message, minimum, fix_hint}`.

## Environment

| Variable | Meaning |
|---|---|
| `PUMPFUN_TRADE_API_KEY` | the `pp_…` key |
| `PUMPFUN_TRADE_API_URL` | override the base URL |
| `PUMPFUN_TRADE_STATE_DIR` | local ledger (default `~/.pumpfun-trade`) |
| `PUMPFUN_TRADE_STRICT_VERSION=1` | make a cached upgrade requirement blocking |
