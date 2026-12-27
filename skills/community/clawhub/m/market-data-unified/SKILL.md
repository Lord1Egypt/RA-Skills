---
name: market-data-unified
description: Unified public market data across Binance, Bybit, OKX, and Hyperliquid — tickers, order books, OHLCV candles, funding rates, and cross-exchange price comparison via ccxt. No API keys required. Use when user asks to "compare prices across exchanges", "what's the order book on", "current funding rate for", "pull BTC candles from binance and okx", "best bid/ask for ETH anywhere", or "cross-exchange market data".
version: 1.0.0
homepage: https://github.com/eplt/trading-skills-suite
metadata:
  openclaw:
    emoji: "📡"
    requires:
      bins:
        - python3
    install:
      - kind: uv
        package: ccxt
        label: "Install ccxt"
    files:
      - "scripts/*"
---

# Market Data Unified

One normalized JSON shape for public market data across four venues, built on ccxt's unified API. Read-only, keyless, and rate-limited per exchange. Designed as the data substrate for the wider trading-skills suite (signals, portfolio, execution).

## When to Use

- Compare prices / find best bid and ask across exchanges
- Fetch order books (depth), OHLCV candles, or perpetual funding rates
- Pull the same symbol from multiple venues in one pass to check spreads or detect divergence
- Any task needing public market data without writing per-exchange API code

## Usage

```bash
# Ticker on one venue (default: binance)
python3 {baseDir}/scripts/market_data.py ticker BTC/USDT

# Ticker everywhere
python3 {baseDir}/scripts/market_data.py ticker BTC/USDT -x binance -x bybit -x okx -x hyperliquid

# Cross-exchange comparison with best bid/ask summary
python3 {baseDir}/scripts/market_data.py compare ETH/USDT -o json

# Order book, 10 levels
python3 {baseDir}/scripts/market_data.py book SOL/USDT -d 10

# Candles (perpetual symbols: `:USDT` suffix on bybit/okx, `:USDC` on Hyperliquid)
python3 {baseDir}/scripts/market_data.py ohlcv "BTC/USDT:USDT" -x bybit -tf 4h -l 200

# Funding rates (binance auto-routes to its futures API; others need perp symbols)
python3 {baseDir}/scripts/market_data.py funding "BTC/USDC:USDC" -x hyperliquid
python3 {baseDir}/scripts/market_data.py funding "BTC/USDT:USDT" -x bybit -x okx
```

### CLI Flags

| Flag | Default | Description |
|------|---------|-------------|
| `op` | *(required)* | One of `ticker`, `book`, `ohlcv`, `funding`, `compare` |
| `symbols` | *(required)* | One or more unified symbols; `compare` takes exactly one |
| `-x / --exchange` | `binance` (`compare`: all) | Repeatable: `binance`, `bybit`, `okx`, `hyperliquid` |
| `-m / --market` | `spot` | `spot` or `futures` (affects binance routing) |
| `-d / --depth` | `20` | Order book levels for `book` (1–200) |
| `-tf / --timeframe` | `1h` | `1m`…`1M` (ccxt timeframes) |
| `-l / --limit` | `100` | Candle count for `ohlcv` (1–500) |
| `-o / --output` | `table` | `table` (human) or `json` (machine) |

Exit codes: `0` all rows succeeded · `1` at least one error row · `2` invalid arguments.

## Output Structure

```json
{
  "meta": { "op": "ticker", "market": "spot", "exchanges": ["binance"], "generated": "..." },
  "results": [
    {
      "op": "ticker", "exchange": "binance", "symbol": "BTC/USDT",
      "ts": "2026-12-23T08:00:00+00:00",
      "data": { "last": 97432.1, "bid": 97430.0, "ask": 97435.5, "spread_pct": 0.0056,
                "change_pct_24h": 2.41, "high_24h": 98000.0, "low_24h": 95000.5,
                "volume_base_24h": 1234.5, "volume_quote_24h": 120000000.0 },
      "error": null
    }
  ],
  "summary": null
}
```

`compare` adds a `summary` with `best_bid`, `best_bid_exchange`, `best_ask`, `best_ask_exchange`. A failing venue produces an `error` string in its row — other venues still return data.

## External Endpoints

| Endpoint | Data Sent | Purpose |
|----------|-----------|---------|
| `api.binance.com`, `api.bybit.com`, `www.okx.com`, `api.hyperliquid.xyz` (all via ccxt) | Symbol + timeframe + limits | Public market data (REST, read-only) |

## Security & Privacy

- **No API keys** — public data only; nothing to leak or scope
- **Read-only** — no order, transfer, or account endpoints are reachable (no credentials exist)
- **Computation local** — output goes to stdout only
- Exchange list is a fixed literal map in source; unsupported ids are refused before any network call

## Limitations

- Symbols must exist on each requested venue; use unified notation (`BTC/USDT` spot; perps `BTC/USDT:USDT` on bybit/okx/binance, `BTC/USDC:USDC` on Hyperliquid — it is USDC-collateralized).
- Funding rates are perpetual-only; binance auto-routes to its futures client, other venues need perp symbols.
- Order book depth beyond ~200 levels and >500 candles per call are clamped by ccxt/venue limits.
- No WebSocket streaming in v0.1.0 (poll on demand).
