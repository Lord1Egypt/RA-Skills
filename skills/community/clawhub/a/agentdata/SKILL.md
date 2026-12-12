---
name: agentdata
description: "Crypto risk checks for agents, paid per call in USDC on Base via x402 (two endpoints also in USDG on Robinhood Chain) (from $0.002, no account, no API key): memecoin risk assessments with a one-line headline (real-asset liquidity, honeypot, sell tax, holder concentration, wash trading, the creator's earlier tokens; on Robinhood Chain also Pons curve tokens), lending health of a wallet on Base (Aave v3, Compound v3, Moonwell, Morpho Blue) with always-on alerts, ETH and BTC prices and stablecoin pegs read from Base DEX pools, the x402 payment market measured on-chain, labelled crypto headlines, crypto text classification, sentiment from three readings, gas prices and Base network activity, signed receipts, records anchored on Base. Every assessment that makes a prediction has a public track record. Use when the user asks about a new token's risk, how close a wallet is to liquidation, crypto headlines, market mood or gas, or wants crypto data an agent can pay for itself."
homepage: https://agentdata-api.com
metadata:
  {
    "openclaw":
      {
        "emoji": "📈",
        "homepage": "https://agentdata-api.com",
        "requires": { "bins": ["curl"] },
      },
  }
---

# AgentData

Crypto risk checks at `https://agentdata-api.com`, sold per request through the x402 protocol: an
endpoint answers `402 Payment Required` with its price, the caller pays in USDC on Base (the memecoin risk check and sentiment also accept USDG on Robinhood Chain), and the data
comes back. No account and no API key. Settlement gas is paid by the service, so the buying wallet
needs USDC only, no ETH.

What sets it apart: every memecoin assessment is filed as a claim before its outcome exists, each
day of records is committed to Base as a Merkle root, and the hit rate is published against a naive
baseline, misses included. AgentData sells only data whose sources allow reselling it: what it does not measure on-chain
itself comes from sources that permit it. Since 2026-11-29 it offers no exchange market data, and
those endpoints answer `410`.

## Step 1: start free

These cost nothing and need no wallet:

```bash
curl -s https://agentdata-api.com/api/try/sentiment       # Fear & Greed index by alternative.me
curl -s https://agentdata-api.com/calibration             # track record of every assessment
curl -s https://agentdata-api.com/pricing                 # every price in one call, for a budget
curl -s https://agentdata-api.com/info                    # live catalogue with current prices
```

The sample is rate-limited to 30 requests a minute.

**Read `/calibration` before treating an assessment as a predictor.** It reports the hit rate and
whether it beats a naive baseline. Most new tokens collapse within a week whatever the assessment says (our own record of
the Base launch list builds from 2026-12-06): treat a memecoin assessment as a list of concrete red flags,
never as a buy or sell signal. All data is descriptive, not investment advice; the service is for
business use: https://agentdata-api.com/terms.

## Step 2: paying

Prices are in the `402` reply, in `/pricing` and in `/info`; they are what the service charges, so do
not rely on a remembered price. Most calls cost $0.002 to $0.005.

**Do not spend the user's money without their go-ahead.** Say what you want to call and what it costs,
and keep to a budget they set.

### With the AgentData MCP server (simplest)

The npm package `agentdata-mcp` pays automatically from a buyer wallet, with a per-call cap
(`AGENTDATA_MAX_PAYMENT_USDC`, default 0.05) and a per-process budget
(`AGENTDATA_SESSION_BUDGET_USDC`, default 1.00). It exposes every endpoint as a tool.
The three free tools are marked read-only, so OpenClaw can run them without asking; the paid ones are
not, so it asks before each call that would pay. Leave it that way.

The user sets this up, not you:

1. A **dedicated** wallet holding only a few USDC on Base. Never a main wallet.
2. Its private key in the environment of the process that runs OpenClaw, for example
   `export AGENTDATA_BUYER_PRIVATE_KEY=0x...` before starting the gateway. Never ask the user to
   paste a key into the chat, and never print it.
3. Then register the server. The key is referenced, not written into the config; OpenClaw fills
   `${...}` in from its own environment when it starts the server:

```bash
openclaw mcp add agentdata --command npx --arg=-y --arg agentdata-mcp \
  --env 'AGENTDATA_BUYER_PRIVATE_KEY=${AGENTDATA_BUYER_PRIVATE_KEY}' \
  --env AGENTDATA_SESSION_BUDGET_USDC=0.50 --no-probe
openclaw mcp probe agentdata     # expect 28 tools
```

`--no-probe` is needed: the check that `mcp add` runs before saving passes `${...}` through as text,
the server rejects that as a key and nothing is saved. `mcp probe` afterwards fills it in. The same
happens later if the variable is missing from OpenClaw's environment: the server does not start.
Without a key at all (leave out the first `--env` and `--no-probe`), the server still runs and answers
the free tools; paid tools then return the payment requirements instead of data.

**The wallet must be a plain account.** A wallet that delegates to a contract through EIP-7702 cannot
pay this way: USDC then checks the signature through the delegate contract, which rejects it, and every
payment fails with `invalid_exact_evm_transaction_simulation_failed`. `eth_getCode` of the wallet
address must return `0x`.

### Without MCP

Any x402 v2 client works: send the request, read the base64 JSON `PAYMENT-REQUIRED` header, sign the
Base USDC requirement as an ERC-3009 `TransferWithAuthorization`, and resend with `PAYMENT-SIGNATURE`.
Echo the chosen requirement unchanged; the server compares it with what it issued. Full steps:
https://agentdata-api.com/llms.txt

## What to call

| Need | Endpoint | Price |
| --- | --- | --- |
| One memecoin on Solana, Base or Robinhood Chain (also Pons tokens still on their curve) | `/api/memecoin/risk?chain=base&token=<0x…>` | $0.005 |
| Profile of a wallet on Base: type, Basename, activity, holdings, 7-day USDC flows, x402, sanctions, lending | `/api/wallet/profile?address=<0x…>` | $0.010 |
| How close a wallet is to liquidation on Base (Aave v3, Compound v3, Moonwell, Morpho Blue) | `/api/wallet/risk?address=<0x…>` | $0.005 |
| ETH and BTC price from Base DEX pools, with 30-minute average | `/api/dex-prices` | $0.002 |
| USDT, DAI, USDbC peg against USDC on Base | `/api/stablecoin-peg` | $0.002 |
| Funding and borrowing on GMX v2 perps (Arbitrum), per side, net per year | `/api/perp-funding?asset=ETH` | $0.002 |
| Positioning on GMX v2 per asset: open interest long/short, long share, change over 1 h / 24 h / 7 d | `/api/perp-positioning?asset=ETH` | $0.003 |
| Hourly candles of liquid Base pairs (ETH, BTC, LSTs, EURC, AERO, VIRTUAL …) from Uniswap v3 swaps, checked against a second pool | `/api/dex-candles?pair=ETH-USDC` | $0.003 |
| Gas advice for Base, Ethereum or Arbitrum: send now or wait, fee fields, cost of a transfer or swap | `/api/gas-advice?chain=ethereum` | $0.002 |
| Liquidations in Base lending (Aave v3, Compound v3, Moonwell, Morpho Blue), per protocol and asset | `/api/liquidations?hours=24` | $0.003 |
| Balances, account type (wallet, EIP-7702 delegation, contract), a decoded transaction or a token contract on Base, Arbitrum or Robinhood Chain | `/api/chain/balances?chain=base&address=0x…` (also `/account`, `/tx?hash=`, `/token`) | $0.002 |
| Price of a token on Robinhood Chain (Uniswap v4, v3, v2-style pools): USD price, change 1 h / 24 h, volume, hourly candles | `/api/robinhood/price?token=0x…` | $0.003 |
| Most traded tokens, risers or fallers on Robinhood Chain (Uniswap v4, v3, v2-style pools) | `/api/robinhood/movers?sort=volume` | $0.003 |
| The x402 payment market on Base per day (payments, payers, facilitator share) | `/api/x402/market?days=7` | $0.005 |
| Check an x402 recipient before paying: sanctions lists, wallet or contract, its payment history | `/api/x402/payee?address=<payTo>` | $0.005 |
| New token launches on Base, found on-chain and assessed (real-asset liquidity from $10,000) | `/api/memecoin/launches?hours=24` | $0.010 |
| Be woken when a wallet's health falls (`webhook=` or `ntfy=`) | `/api/watch?signal=wallet-health&subject=<0x…>&op=below&threshold=1.3` | $0.010 |
| Crypto headlines from The Defiant, each labelled (assets, sentiment, relevance) | `/api/news?hours=24` | $0.003 |
| Label one crypto text (see Privacy) | `/api/grid/classify?text=<up to 1,000 chars>` | $0.005 |
| Market mood: Fear & Greed, GMX positioning, news tone | `/api/sentiment` | $0.002 |
| Gas on Base and Ethereum, Solana priority fees | `/api/gas-prices` | $0.002 |
| Base network activity | `/api/base-activity` | $0.003 |

The full list with every parameter is in `/info` and `/openapi.json`. On Solana the memecoin check
covers liquidity and pool age; contract powers and holders are checked on Base and Robinhood Chain.

## Errors

| Reply | Meaning | What to do |
| --- | --- | --- |
| `402` without a payment | the price | pay, or stop if it is over budget |
| `402` after paying | payment rejected; the reason is in the `error` field of the decoded `PAYMENT-REQUIRED` header | `..._insufficient_balance`: the wallet needs USDC; `..._simulation_failed`: see EIP-7702 above |
| `400` / `422` | the request is wrong (bad address, text that looks like personal data) | fix the request; nothing was charged |
| `410` | the endpoint was withdrawn because its source does not allow reselling | use `/pricing` for what is offered |
| `451` | the paying address is on a sanctions or USDC block list | nothing was charged |
| `502` | an upstream source failed | retry later; nothing was charged |

A payment is only settled when the data is delivered with status 200.

## Receipts

Every paid answer carries a signed receipt (`X-AgentData-Receipt` and `X-AgentData-Receipt-Signature`;
over MCP it is appended to the tool result). It binds the SHA-256 of the answer to the request and to
the payment authorization's nonce. Keep it if you may need to show later what data a decision was
based on. Signer and how to check: `https://agentdata-api.com/.well-known/agentdata-receipts.json`;
free check: `/receipts/verify?receipt=&signature=`.

## Checking a record yourself

Each recorded day can be recomputed and compared with the root published on Base:
`https://agentdata-api.com/anchors?verify=YYYY-MM-DD`.

## Privacy

Requests carry no account. The paying wallet address is visible on-chain, like any USDC transfer, and
is used by the service to keep watches per wallet. Text sent to `/api/grid/classify` is processed in
plain text by independent GPU operators on AI Power Grid: never send anything private there. Like any
web service it logs requests (time, path, status, IP address, user agent) for operation and rate
limiting. Details: https://agentdata-api.com/privacy
