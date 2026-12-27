---
name: multi-exchange-portfolio
description: Read-only portfolio aggregation across Binance, Bybit, OKX, and Hyperliquid — balances, derivative positions, and USD totals in one view via ccxt. Never places orders or moves funds. Use when user asks to "show my portfolio", "what am I holding across exchanges", "check my balances", "open positions and PnL", "how much USDT on each exchange", or "aggregate my account value".
version: 1.0.0
license: MIT
homepage: https://github.com/eplt/trading-skills-suite
metadata:
  openclaw:
    emoji: "💼"
    requires:
      bins:
        - python3
    install:
      - kind: uv
        package: ccxt
        label: "Install ccxt"
    primaryEnv: BINANCE_API_KEY
    envVars:
      - { name: BINANCE_API_KEY, required: false, description: "Read-only Binance API key" }
      - { name: BINANCE_API_SECRET, required: false, description: "Binance secret" }
      - { name: BYBIT_API_KEY, required: false, description: "Read-only Bybit API key" }
      - { name: BYBIT_API_SECRET, required: false, description: "Bybit secret" }
      - { name: OKX_API_KEY, required: false, description: "Read-only OKX API key" }
      - { name: OKX_API_SECRET, required: false, description: "OKX secret" }
      - { name: OKX_API_PASSPHRASE, required: false, description: "OKX passphrase" }
      - { name: HYPERLIQUID_PRIVATE_KEY, required: false, description: "Agent-wallet key (see Security)" }
      - { name: HYPERLIQUID_WALLET_ADDRESS, required: false, description: "Master address for the agent" }
    files:
      - "scripts/*"
---

# Multi-Exchange Portfolio

One command gives you balances, open derivative positions, and a USD total across every venue you've configured read-only keys for. Strictly read-only by construction: the code paths are only `fetch_balance`, `fetch_positions`, and public `fetch_ticker` pricing.

## When to Use

- "What's my total portfolio value across exchanges?"
- "Show my open perp positions and P&L"
- "How much USDT is sitting on each venue?"
- Aggregation that no single exchange app can do (Binance spot + Bybit perps + OKX + Hyperliquid in one table)

## Prerequisites & Security (read first)

- **Create read-only API keys** with trading and withdrawal disabled. Binance: enable "Read-Only" permission and whitelist your IP. OKX: set permissions to "Read" only. Bybit: read-only key type.
- **Hyperliquid: use an API (agent) wallet, never your master key.** In the Hyperliquid UI → Settings → API, add an agent wallet; the agent can read info but cannot withdraw, transfer, or (unlike a trading agent) even place orders once scoped. Export its private key into `HYPERLIQUID_PRIVATE_KEY` and set `HYPERLIQUID_WALLET_ADDRESS` to your master address.
- All key material stays in your environment; nothing is written to disk, logged, or sent anywhere except each exchange's official API host over HTTPS.
- No credentials configured → the tool exits with code 2 and tells you; it never guesses.

## Usage

```bash
# Full snapshot across configured venues
python3 {baseDir}/scripts/portfolio.py snapshot

# One venue, machine-readable
python3 {baseDir}/scripts/portfolio.py snapshot -x binance -o json

# Balances only / positions only, and skip price tickers for a pure-raw view
python3 {baseDir}/scripts/portfolio.py balances -x okx -x bybit
python3 {baseDir}/scripts/portfolio.py snapshot --no-price
```

Exit codes: `0` clean · `1` at least one venue errored · `2` no credentials / bad args.

## Output

```json
{
  "meta": { "op": "snapshot", "exchanges": ["binance", "bybit", "okx", "hyperliquid"] },
  "degraded": false,
  "exchanges": [
    { "exchange": "binance", "error": null, "assets": 3, "positions": 0,
      "asset_detail": [ { "code": "BTC", "amount": 0.6, "price_usd": 45000.0, "value_usd": 27000.0 } ] }
  ],
  "summary": {
    "total_assets_usd": 32500.0,
    "asset_totals_usd": { "BTC": 27000.0, "USDT": 1000.0, "ETH": 4500.0 },
    "positions": [ { "exchange": "bybit", "symbol": "BTC/USDT:USDT", "side": "long",
                     "notional_usd": 9000.0, "uPnl": 200.0, "leverage": 3 } ],
    "unpriced_assets": []
  }
}
```

- Assets without a `<CODE>/USDT` market on the pricing venue appear in `unpriced_assets` and `degraded: true` — totals never silently pretend to be complete.
- Stables (USDT/USDC/USD/DAI) are valued at 1.0 by convention; this is a reporting estimate, not a redemption promise.

## External Endpoints

| Endpoint | Data Sent | Purpose |
|----------|-----------|---------|
| `api.binance.com`, `api.bybit.com`, `www.okx.com`, `api.hyperliquid.xyz` (via ccxt) | API key + HMAC signature (public tickers: none) | Read own balances/positions; price assets |

No order, transfer, withdrawal, or deposit endpoints are called — the code contains no such calls.

## Limitations

- v1.0.0 aggregates spot balances + unified positions; DeFi/HyperEVM holdings, subaccounts, and historical P&L are out of scope.
- Exchange rate precision: USD valuation via last-trade tickers; during illiquid moments totals can drift.
- Hyperliquid spot tokens without a USDT pair will be unpriced (shown explicitly).
