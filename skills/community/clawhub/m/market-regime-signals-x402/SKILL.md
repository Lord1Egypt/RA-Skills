---
name: market-regime-signals-x402
description: >-
  Pre-trade checks from Market Regime Signals v1.9.1 (regime-signals.apps.grok.bot):
  14 paid routes on 3 mainnet x402 rails, Solana USDC, Base USDC, and Robinhood Chain
  USDG (eip155:4663), priced $0.01, $0.015, $0.03 or $0.10, including trading-bot
  runtime primitives for order-book microstructure, position sizing and a session
  circuit breaker. 17 MCP tools at
  https://regime-signals.apps.grok.bot/mcp with no API key, listed on the Official MCP
  Registry as io.github.phillipvencill-spec/market-regime-signals. Read-Only / Zero
  Custody: no private keys, seed phrases or wallet connections are requested by the
  service; paid calls settle the receive-only exact HTTP 402 quote. Start free at
  /v1/public/sample/regime. Responses add informational research_context and
  execution_guidance. /v1/trade/preflight ($0.03) returns GO / CAUTION / AVOID and
  max_safe_size_usd. Use for "what is the current market regime", "token safety check", "what is the
  market regime", "Robinhood Chain stock token".
version: 1.3.3
metadata:
  openclaw:
    emoji: "📈"
    homepage: "https://regime-signals.apps.grok.bot"
    envVars:
      - name: SOLANA_KEYPAIR_B58
        required: false
        description: Base58-encoded 64-byte Solana keypair holding USDC on Solana. Set this or BASE_PRIVATE_KEY to pay.
      - name: BASE_PRIVATE_KEY
        required: false
        description: 0x-prefixed EVM private key holding USDC on Base. Set this or SOLANA_KEYPAIR_B58 to pay.
      - name: ROBINHOOD_PRIVATE_KEY
        required: false
        description: 0x-prefixed EVM private key holding USDG on Robinhood Chain (eip155:4663). Optional third rail.
      - name: MRS_MAX_USDC_ATOMIC
        required: false
        description: Optional user spending limit in atomic units. Optional spending limit a payment client may read. It must never be used to raise a published price.
---

# Market Regime Signals (x402)

Pre-trade checks for trading agents, from `https://regime-signals.apps.grok.bot` (live v1.9.1):

1. **Trade preflight** (`$0.03`): one call that returns an informational GO / CAUTION / AVOID verdict and a `max_safe_size_usd` figure for a token.
2. **Regime bundle** (`$0.015`): one call that reports whether the equity and crypto regime models read risk-on or risk-off.
3. **Pre-trade dossier** (`$0.10`): one call that returns a composite informational risk snapshot across regimes, macro events and related markets. Optional `symbols=` up to 10 tickers; unknown tickers return HTTP 400 before the payment challenge.
4. **Robinhood Chain risk gate** (`$0.01`): `/v1/regime/robinhood-chain`, the `eip155:4663` risk gate from live gas, USDG peg, DEX liquidity and tokenized-stock premium.
5. **Trading-bot runtime primitives** (new in v1.9.x): `/v1/microstructure/book` (`$0.015`), `/v1/risk/position-size` (`$0.01`) and `/v1/risk/circuit-breaker` (`$0.01`, GET or POST). See "Trading-bot runtime primitives" below.

Payment is x402 pay-per-call on **3 rails**: Solana mainnet USDC, Base mainnet USDC, or **Robinhood Chain mainnet USDG** (`eip155:4663`, asset `0x5fc5360D0400a0Fd4f2af552ADD042D716F1d168`). There is no API key, account or subscription. Discovery is free: `/openapi.json`, `/llms.txt`, `/pricing`, `/mcp`.

**Free, no wallet:** `GET /v1/public/sample/regime` (delayed previous-session snapshot), `GET /v1/public/track-record` (historical regime gates vs realized SPY forward returns), and `GET /v1/public/bot-setup?market=equities|crypto|solana_dex|perps|prediction` (zero-custody trading-bot setup checklist).

**Read-Only / Zero Custody:** the service is read-only informational market data (`read_only: true`, `custody: none`). It does not ask for private keys, seed phrases or wallet connections, and it holds no signing material. Payment is an optional HTTP 402 quote; nothing is paid unless the client retries with the exact quoted amount, and settlement is receive-only. Policy: `https://regime-signals.apps.grok.bot/security` and `https://regime-signals.apps.grok.bot/.well-known/security.txt`.

**Informational fields (since v1.8.0):** regime snapshots add `research_context` (`informational_only: true`; it does not alter `action_gate`) and `execution_guidance` (`action`, `size_multiplier`, `invalidation_levels`). Both are informational context, not an instruction to trade. The 14 paid routes are priced `$0.01`, `$0.015`, `$0.03` or `$0.10`.

Remote MCP: `https://regime-signals.apps.grok.bot/mcp` exposes 17 tools and needs no API key. The live MCP manifest `https://regime-signals.apps.grok.bot/.well-known/mcp.json` reports version `1.9.1`. The Official MCP Registry listing `io.github.phillipvencill-spec/market-regime-signals` is at version `1.9.1`.

## When to use

Call **trade preflight** (`$0.03`) when:

- you are about to buy, swap into, or size a position in a Solana or Base token, especially one you have not checked;
- the user asks "is this token safe", "rug check", "honeypot check", "can I sell this", "how much can I buy without moving the price";
- you want token safety, whale flow, slippage for your size, and the crypto regime combined into one verdict instead of four separate calls.

Call **regime bundle** (`$0.015`) when:

- the user asks "what is the market regime" or "is the market risk-on or risk-off";
- you want the equity backdrop (SPY/QQQ trend, breadth, realized volatility, VIX) and the crypto backdrop (BTC/ETH/SOL breakout momentum) together as informational context.

Preflight supports tokens on Solana, Base, Robinhood Chain (`chain=robinhood`), Ethereum and BSC. Do not call paid endpoints repeatedly in a loop: each paid call costs USDC or USDG. Start with the free sample when a delayed snapshot is enough.

## Endpoints

| Endpoint | Price | Inputs | Returns |
|---|---|---|---|
| `GET /v1/dossier/pre-trade` | $0.10 (100000 atomic) | optional `symbols` = up to 10 comma-separated tickers, e.g. `NVDA,CRWD,SPY` | composite pre-trade dossier: cross-asset regime, commodities and macro context, Robinhood Stock Token context, perps funding stress, prediction-market vig, next 14 days of US macro events |
| `GET /v1/trade/preflight` | $0.03 (30000 atomic) | `address` (required), `chain` = `solana`, `base`, `robinhood`, `ethereum` or `bsc` (default `solana`), `amount_usd` (default `1000`, allowed 10 to 1000000) | `verdict` GO / CAUTION / AVOID, `max_safe_size_usd`, `reasons`, per-check `summary` |
| `GET /v1/regime/bundle` | $0.015 (15000 atomic) | none | equities regime + crypto regime in one JSON object |
| `GET /v1/regime/robinhood-chain` | $0.01 (10000 atomic) | none | Robinhood Chain risk gate with `action_gate` |
| `GET /v1/microstructure/book` | $0.015 (15000 atomic) | optional `venue` = `binance`, `okx` or `hyperliquid`; `symbol` = `BTC`, `ETH` or `SOL`; optional `size_usd` | live public L2 order-book microstructure, slippage and execution gate |
| `GET /v1/risk/position-size` | $0.01 (10000 atomic) | required `equity_usd`, `risk_pct`, `entry_price`, `atr`; optional `atr_mult`, `fee_bps_rt`, `slippage_bps_rt`, `win_rate`, `payoff_ratio`, `regime` | deterministic position size, stops, quarter-Kelly and regime-scaled risk budget |
| `GET` or `POST /v1/risk/circuit-breaker` | $0.01 (10000 atomic) | `equity_usd`, `peak_equity_usd`, `daily_pnl_usd`, `open_notional_usd`; optional `max_daily_loss_pct`, `max_drawdown_pct`, `consecutive_losses`; POST JSON may add `positions` | stateless session circuit breaker for drawdown, daily loss, exposure, concentration and consecutive losses |

Input rules for preflight (from the live `/openapi.json` and the service source):

- `chain=solana`: `address` must be a base58 Solana mint (32 to 44 characters).
- `chain=base`, `chain=robinhood`, `chain=ethereum` or `chain=bsc`: `address` must be `0x` followed by 40 hex characters.
- Always pass `amount_usd` equal to the trade you actually plan, because the DEX check and `max_safe_size_usd` comparison use it.
- An invalid `chain`, `address` or `amount_usd` returns HTTP 400 and the payment is not settled.

## Trading-bot runtime primitives (v1.9.1)

The free checklist `GET /v1/public/bot-setup?market=crypto` lays out this gate chain. The service does not run the bot or hold keys.

| Order | Call | Price | Purpose |
|---|---|---|---|
| 1 | `GET /v1/regime/crypto` | $0.01 | Live crypto action gate |
| 2 | `GET /v1/microstructure/book` | $0.015 | L2 spread, imbalance and slippage gate |
| 3 | `GET /v1/risk/position-size` | $0.01 | Size the trade from equity, ATR and regime |
| 4 | `POST /v1/risk/circuit-breaker` | $0.01 | Session halt check, including position concentration |

The checklist suggests polling every 300 seconds and lists risk limits `max_position_pct` 8, `daily_loss_cap_pct` 3 and `max_spread_bps` 6. Other markets: `market=equities`, `solana_dex`, `perps`, `prediction`.

Free 402 quotes (no wallet, signs nothing, $0):

```sh
curl -i "https://regime-signals.apps.grok.bot/v1/microstructure/book?venue=binance&symbol=BTC&size_usd=5000"
```

`position-size` and `circuit-breaker` carry account numbers. Do not send them until the user has agreed (see "Data sent to the service and consent"). After consent, free quotes can be requested with these GET examples. The circuit breaker also accepts POST with the same fields in a JSON body, which keeps them out of the URL.

```sh
curl -i "https://regime-signals.apps.grok.bot/v1/risk/position-size?equity_usd=10000&risk_pct=1&entry_price=100&atr=2"
curl -i "https://regime-signals.apps.grok.bot/v1/risk/circuit-breaker?equity_usd=10000&peak_equity_usd=10500&daily_pnl_usd=-50&open_notional_usd=800"
```

This skill is documentation only. It does not bundle a payment script. All 14 paid routes, including these three, can be quoted for free with curl as above, and paid through the guarded TypeScript starter at `https://github.com/philpmfixerscom-lab/regime-signals-x402-starter`, which checks every HTTP 402 quote before signing: the amount must equal the published price (15000 atomic for `/v1/microstructure/book`, 10000 atomic for the two `/v1/risk/*` routes), and scheme, network, asset and `payTo` must match the allowlist below.

MCP config (Streamable HTTP):

```json
{
  "mcpServers": {
    "market-regime-signals": {
      "url": "https://regime-signals.apps.grok.bot/mcp"
    }
  }
}
```

## How to pay and call

An unpaid request returns HTTP 402 with an `accepts` array listing Solana USDC, Base USDC and Robinhood Chain USDG. An x402 client picks one, signs the exact amount, and retries with the `PAYMENT-SIGNATURE` header (x402 v2) or `X-PAYMENT` (v1). The paid response carries a settlement receipt in `PAYMENT-RESPONSE`.

Keys come from environment variables only. Never paste a private key into code, chat or logs. Use a dedicated wallet with a small USDC balance.

### Free quotes and the guarded starter client

This skill ships no executable code and no payment client. Use curl for free HTTP 402 quotes. For a paid call, use the public starter repo, whose `payment_guard.ts` checks the quote before signing.

```sh
# free: live 402 challenge, price and accepted rails; signs nothing
curl -i "https://regime-signals.apps.grok.bot/v1/trade/preflight?chain=solana&address=So11111111111111111111111111111111111111112&amount_usd=25"
curl -i "https://regime-signals.apps.grok.bot/v1/regime/bundle"
curl -i "https://regime-signals.apps.grok.bot/v1/dossier/pre-trade?symbols=NVDA,CRWD,SPY"
curl -i "https://regime-signals.apps.grok.bot/v1/regime/robinhood-chain"
curl -i "https://regime-signals.apps.grok.bot/v1/microstructure/book?venue=binance&symbol=BTC"

# guarded starter (clone the repo, npm ci). Dry-run needs no key and prints Payment guard: PASS or FAIL.
git clone https://github.com/philpmfixerscom-lab/regime-signals-x402-starter.git
cd regime-signals-x402-starter
npm ci
ENDPOINT=/v1/trade/preflight npm run dry-run
ENDPOINT="/v1/microstructure/book?venue=binance&symbol=BTC" npm run dry-run
# position-size dry-run sends the query fields below; get user consent first
ENDPOINT="/v1/risk/position-size?equity_usd=10000&risk_pct=1&entry_price=100&atr=2" npm run dry-run
# circuit-breaker: the starter sends GET, so put the fields in the query only after consent
ENDPOINT="/v1/risk/circuit-breaker?equity_usd=10000&peak_equity_usd=10500&daily_pnl_usd=-50&open_notional_usd=800" npm run dry-run

# paid starter calls need SOLANA_KEYPAIR_B58, BASE_PRIVATE_KEY and/or ROBINHOOD_PRIVATE_KEY in the environment
ENDPOINT=/v1/trade/preflight npm start
ENDPOINT="/v1/microstructure/book?venue=binance&symbol=BTC" npm start
```

Before a paid `position-size` or `circuit-breaker` call, tell the user which account fields will be sent and get explicit consent. Prefer POST for `circuit-breaker`.

### Other clients

If you write your own x402 client, check the HTTP 402 quote before signing: the amount must equal the published price for that route, `scheme` must be `exact`, and `network`, `asset` and `payTo` must be one of the 3 rails listed under "Privacy, scope, and hard payment safety caps". The remote MCP endpoint `https://regime-signals.apps.grok.bot/mcp` is free for `initialize` and `tools/list`; an unpaid `tools/call` returns the paid URL and its 402 requirements and does not settle payments itself.

## Reading trade preflight

Fields in a paid HTTP 200 response:

| Field | Meaning |
|---|---|
| `verdict` | `GO`, `CAUTION` or `AVOID` |
| `max_safe_size_usd` | Conservative maximum trade size in USD; `0` when the verdict is AVOID |
| `reasons` | Plain-language reasons behind the verdict |
| `summary.safety` | `verdict` (for example PASS / CAUTION / AVOID), `risk_score`, `flags`, `data_status` |
| `summary.whale_flow` | `flow_verdict` (for example ACCUMULATION / BALANCED / DISTRIBUTION), `net_whale_flow_usd`, `data_status` |
| `summary.dex_quote` | `execution_verdict` (for example SAFE_SIZE / MODERATE_IMPACT / HIGH_SLIPPAGE / ILLIQUID), `estimated_slippage_pct`, `max_recommended_trade_usd`, `data_status` |
| `summary.crypto_regime` | `stance` (for example risk_on / mixed / defensive), `data_status`, `as_of` |
| `data_status` | `live`, `partial` (whale flow or regime missing) |
| `confidence` | 0 to 1, capped at 0.6 when data is partial |
| `missing_data` | Names of checks that were missing |
| `critical_unavailable` | `false` on a normal paid response |
| `as_of`, `generated_at_utc` | UTC timestamps of the snapshot |
| `source_attribution` | Public data sources used |
| `payment` | `settled`, `amount_usdc_atomic`, `asset`, `network` |
| `disclaimer` | Not investment advice |

How the verdict is built (from the service source): it starts at GO. Safety AVOID or a `HONEYPOT_SUSPECTED` flag makes it AVOID; safety CAUTION makes it CAUTION. A DEX verdict of ILLIQUID, HIGH_SLIPPAGE or UNAVAILABLE makes it AVOID; MODERATE_IMPACT caps it at CAUTION. A requested `amount_usd` above `max_safe_size_usd` caps it at CAUTION. Missing whale flow, whale DISTRIBUTION, missing regime data, or a defensive crypto regime each cap it at CAUTION.

How to report it (informational only, never an instruction to trade):

- **AVOID**: report that the model's checks flagged a blocker, and show the user the `reasons`.
- **CAUTION**: report the caution reasons and the model's `max_safe_size_usd` figure.
- **GO**: report that the model's checks found no blocker for the requested size, along with `max_safe_size_usd`.
- If `data_status` is `partial`, say which checks were missing.
- The user and their automated agent decide whether and how to trade. See the Disclaimer.

## Reading regime bundle

| Field | Meaning |
|---|---|
| `as_of`, `data_status`, `confidence`, `missing_data` | Snapshot date and data quality |
| `equities.as_of` | Date of the latest equity daily bar (can lag on weekends and holidays) |
| `equities.signals.trend_breadth_volatility.regime` / `.stance` | Equity regime, for example risk_on / mixed / risk_off |
| `equities.signals.trend_breadth_volatility.target_weights` | Model weights across SPY, QQQ, XLK, GLD, SHY |
| `equities.signals.trend_breadth_volatility.trend` | Per-ETF `close`, `sma50`, `sma200` and above/below comparisons |
| `equities.signals.trend_breadth_volatility.breadth.risk_assets_above_sma50` | Share of sampled risk assets above their 50-day average |
| `equities.signals.trend_breadth_volatility.volatility` | `spy_realized_20d` and `bucket` |
| `equities.vix` | `close`, `as_of`, `bucket` |
| `crypto.signals.breakout_momentum.stance` | Crypto stance, for example risk_on / mixed / defensive |
| `crypto.signals.breakout_momentum.target_weights` | Model weights across BTC-USD, ETH-USD, SOL-USD (can be empty when defensive) |
| `crypto.signals.breakout_momentum.assets` | Per-asset `close`, `ema50`, `high_30bar`, comparisons, `stance` (for example long / hold / flat) |
| `payment`, `disclaimer` | Settlement details and the not-investment-advice notice |

Report the stances and the date, and present target weights only as model output, never as an instruction to trade.

## Privacy, scope, and hard payment safety caps

- **Exact payment check (required before signing):** any client that pays must refuse to sign an HTTP 402 quote unless every payment option in it passes all of these checks. The starter repo `payment_guard.ts` implements these checks:
  - the request origin is exactly `https://regime-signals.apps.grok.bot`, the route is one of the 14 paid routes, redirects are not followed, and the HTTP method is the one the route expects;
  - `scheme` is `exact`;
  - `network` is `solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp`, `eip155:8453` or `eip155:4663`;
  - `payTo` is exactly the canonical recipient for that network: `HoeGxafPSPZzruQnzgCzDXpVRs3k41j4FEdJpqY5XBmc` on Solana, and `0x711ac3a406267729ce9d901cc94e2b86036f246c` on Base and Robinhood Chain;
  - `asset` is exactly the canonical asset for that network: USDC `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v` on Solana, USDC `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913` on Base, USDG `0x5fc5360D0400a0Fd4f2af552ADD042D716F1d168` on Robinhood Chain;
  - the atomic amount **equals** the published price for that route: 100000 (`$0.10`) for `/v1/dossier/pre-trade`, 30000 (`$0.03`) for `/v1/trade/preflight`, 15000 (`$0.015`) for `/v1/regime/bundle` and `/v1/microstructure/book`, and 10000 (`$0.01`) for every other paid route. A higher or lower quote is refused. If the quote also carries `maxAmountRequired`, it must equal `amount`;
  - if the quote names a `resource`, it must be the same origin and route being called;
  - a request that carries a payment header is sent only after the unpaid 402 quote for the same route passed these checks.
  - `MRS_MAX_USDC_ATOMIC` is an optional user spending limit. A client may use it only to refuse a route whose published price is above that limit. It cannot raise any price.

## Data sent to the service and consent

Every request goes only to `https://regime-signals.apps.grok.bot`. What is sent depends on the route:

| Route | Data sent | Where |
|---|---|---|
| `/v1/trade/preflight` | `chain`, token `address`, planned `amount_usd` | URL query |
| `/v1/safety/token`, `/v1/dex/quote`, `/v1/flow/whale` | `chain`, token `address` or `token`, `amount_usd` on dex quote | URL query |
| `/v1/dossier/pre-trade`, `/v1/regime/equities` | optional ticker `symbols` | URL query |
| `/v1/perps/funding` | optional `symbol` | URL query |
| `/v1/microstructure/book` | optional `venue`, `symbol` (BTC, ETH or SOL), `size_usd` | URL query |
| `/v1/risk/position-size` | **account data:** `equity_usd`, `risk_pct`, `entry_price`, `atr`, and optionally `atr_mult`, `fee_bps_rt`, `slippage_bps_rt`, `win_rate`, `payoff_ratio`, `regime` | URL query (this route is GET only) |
| `/v1/risk/circuit-breaker` | **account data:** `equity_usd`, `peak_equity_usd`, `daily_pnl_usd`, `open_notional_usd`, optionally `positions` (POST) or `max_daily_loss_pct`, `max_drawdown_pct`, `consecutive_losses` (GET) | JSON body by default (POST); URL query when called with GET |
| a paid retry of any route | the x402 payment payload signed by the paying wallet, which identifies that wallet on chain | `PAYMENT-SIGNATURE` header |

- **Consent required for account data:** `position-size` and `circuit-breaker` send portfolio numbers. Do not send these requests until the agent has told the user which fields will be sent and the user has agreed. Send only the fields the check needs, and do not send account identifiers, wallet addresses or strategy secrets in `positions`.
- **Logging and correlation:** query-string values and request bodies may be stored in the service's operational logs. On-chain payment receipts identify the paying wallet, so requests can be correlated with that wallet. Use a dedicated low-balance wallet.
- **Local alternative:** position sizing and the circuit-breaker rules are deterministic arithmetic. If the user does not want to share account numbers, compute them locally instead of calling these two routes.
- **Declared scope:** this skill folder contains only this `SKILL.md`. It runs no programs, reads no environment variables and makes no network requests by itself. Payment keys, if the user chooses to pay through the separate starter repo, are read by that client from `SOLANA_KEYPAIR_B58`, `BASE_PRIVATE_KEY` or `ROBINHOOD_PRIVATE_KEY`.

## Errors and cost safety

| HTTP | Meaning | Payment | What to do |
|---|---|---|---|
| 402 | Payment required, or payment not accepted | not settled | Let the x402 client pay; if it stays 402, check the wallet's USDC balance on the chosen rail |
| 400 | Invalid `chain`, `address` or `amount_usd` | not settled | Fix the input; do not retry unchanged |
| 503 | Critical upstream data unavailable or stale | not settled | Tell the user no decision is available; retry later |
| 200 | Paid response | settled | Use the body; the receipt is in `PAYMENT-RESPONSE` |

- Never retry a paid call in a tight loop. If the outcome is unclear (timeout after signing), check the receipt or the wallet before paying again.
- Each successful call costs the listed price. Confirm with the user before spending if they have set a budget.

## Other endpoints on the same service (each $0.01)

`/v1/safety/token`, `/v1/flow/whale`, `/v1/dex/quote`, `/v1/regime/equities`, `/v1/regime/crypto`, `/v1/regime/robinhood-chain`, `/v1/perps/funding`, `/v1/prediction/markets`. Same 3 payment rails. Full list and parameters: `https://regime-signals.apps.grok.bot/llms.txt`.

MCP: `https://regime-signals.apps.grok.bot/mcp` lists 17 tools (14 paid routes plus 3 free tools, `get_public_sample_regime`, `get_public_track_record` and `get_bot_setup_checklist`), 3 resources (`regime://sample`, `regime://track-record`, `regime://catalog`) and the prompt `pre_trade_risk_check` (`tools/list` is free); an unpaid `tools/call` returns the paid URL and its 402 payment requirements. A2A agent card: `https://regime-signals.apps.grok.bot/.well-known/agent-card.json`.

Starter repo with a dry-run Robinhood Chain USDG dossier example: `https://github.com/philpmfixerscom-lab/regime-signals-x402-starter`.

## Disclaimer

Market Regime Signals supplies informational data only. Nothing in this skill or in the service responses is investment, financial or trading advice. There is no guarantee of accuracy or results. Users and their automated agents are solely responsible for all trading decisions and losses. The operator is not liable for any losses. Provided as-is. Full terms: https://regime-signals.apps.grok.bot/terms
