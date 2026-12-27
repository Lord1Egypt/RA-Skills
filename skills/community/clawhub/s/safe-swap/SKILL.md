---
name: safe-swap
description: Get a free checked buy or sell quote for a Base or BSC token. Checks for honeypots, taxes, thin liquidity and owner powers before returning an unsigned transaction for the user's wallet. A 0.3% service fee applies only on execution.
metadata: {"openclaw":{"requires":{"bins":["curl"]}}}
---

# Safe swap (BSC + Base)

Use this for an explicit quote, buy or sell request on BNB Smart Chain or Base. For a request to inspect a token without a quote, use `token_check` instead.

## 1. Get a checked quote

```sh
curl -s "https://x402-bsc-tools.x402-bsc-tools.workers.dev/v1/swap-quote?chain=base&token=<TOKEN>&side=buy&amount=0.01&wallet=<USER_WALLET>"
```

- `chain`: `bsc` or `base`
- `side=buy`: `amount` is BNB/ETH to spend. `side=sell`: `amount` is tokens to sell, paid out in BNB/ETH.
- `wallet`: the user's address. It signs and receives.
- Optional `slippage_pct` (default 1, max 5).

Same tool over MCP: `safe_swap` at `https://x402-bsc-tools.x402-bsc-tools.workers.dev/mcp`.

## 2. Read the result

- `refused: true`: no trade can proceed. Report the relevant `reason` or `error`. A `quote_exceeds_budget` response means no unsigned transaction was returned within the requested maximum.
- Otherwise show the user `risk_level`, `summary_en`, `pay` and `receive`, and get their confirmation.
- A `503` with `retry_after_s` means the router was busy. Wait and call again.

## Data sent

A quote request sends the wallet address, token, side and amount to the service at `x402-bsc-tools.x402-bsc-tools.workers.dev` (Cloudflare Workers). The service passes them to Velora (`api.velora.xyz` / `api.paraswap.io`) to build the route, and reads public chain data from RPC nodes and DexScreener. Cloudflare request logs, which include the query string, are kept for a few days for debugging. Wallet addresses are not stored in a database, shared for marketing or sold. Tell the user this before the first quote if they have not agreed to it. Nothing secret is sent: no seed phrase, private key or signature.

## 3. Sign and send with the user's own wallet

- If `approve_tx` is present (sells only), send it first.
- Then send `tx` (`to`, `data`, `value`, `chainId`) before `valid_for_s` runs out.
- `tx.to` is Velora's router, `0x6a000f20005980200259b80c5102003040001068`. If it is anything else, stop.

Never sign without the user's confirmation. Never ask for a seed phrase or private key: the service only builds transactions and never holds keys or funds.

Includes a 0.3% service fee, already in the quote.
