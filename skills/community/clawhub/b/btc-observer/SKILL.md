---
name: btc-observer
description: Free live Bitcoin intelligence via the BTC Observer MCP server (streamable HTTP, no API key): spot BTC/USDT price and 24h ticker, one-call market snapshot, 21 weighted technical signals + composite long/short score, EMA-cross state, 24-hour Monte Carlo forecast (median, P10/P90, probability up), key levels (Fibonacci, pivots, swing highs/lows, support/resistance) and 2-week spot Bitcoin ETF net flows (daily rows, IBIT/FBTC, green/red days, WoW, pressure vs 450 BTC/day issuance, FLASH-BUY / FLASH-FAKE / YELLOW / RED verdicts, ETF score). Use for any BTC analysis, ETF flow, sentiment or forecast question.
version: 1.0.0
homepage: https://btc-observer.ivanbenks7-e96.workers.dev/
metadata:
  openclaw:
    emoji: "📊"
    category: trading
    tags:
      - bitcoin
      - btc
      - etf
      - crypto
      - mcp
      - trading
      - forecast
      - technical-analysis
    requires:
      bins:
        - curl
      env: []
---

# BTC Observer — Bitcoin market intelligence (MCP)

Free, no-key MCP server for live **BTC/USDT** market data and **spot Bitcoin ETF flows**.
Use it whenever the user asks about Bitcoin's price, technical picture, key levels, a 24h
forecast, or — most importantly — **spot BTC ETF net flows** (IBIT/FBTC, daily inflows and
outflows, pressure, verdicts).

**Speak the user's language** (if the user writes Russian — answer in Russian).

## Server

- **MCP endpoint:** `https://btc-observer.ivanbenks7-e96.workers.dev/mcp`
- Transport: **streamable HTTP**, `POST` JSON-RPC 2.0, stateless (no session, no auth, no API key)
- Protocol: `2025-06-18` (header `mcp-protocol-version: 2025-06-18` is accepted, optional)
- Headers: `Content-Type: application/json`, `Accept: application/json, text/event-stream`
- Rate limit: **20 requests/min per IP** — prefer `btc_report` (one call) over many calls
- Data sources: MEXC public API (Binance-compatible, Binance fallback) + `cryptoetf.today` for ETF
  flows (edge-cached; if upstream is down a last-good snapshot up to 30 days is served and flagged)
- REST fallbacks (same data, plain GET):
  `/api/market`, `/api/etf`, `/api/klines?interval=1h&limit=500`, `/api/ticker`,
  `/api/forecast-accuracy`, `/healthz`

## Tools

| Tool | Arguments | Returns |
|---|---|---|
| `btc_report` | `include_chart` (bool, default `false` — last 240 hourly candles + indicator series, large), `include_daily` (bool, default `true` — per-day ETF rows) | Full snapshot in one call: `price`, `ticker`, `indicators` (28 values), `signals` (21 weighted votes), `composite {score,label,confidence}`, `emaCross {score,state,label,stack,lastEvent}`, `prediction` (24h Monte Carlo), `levels {fibonacci,pivots,swing_highs,swing_lows,support,resistance}`, `etf` (2W flows), `longTerm {score,label,confidence,details,signals}`, `updatedAt` |
| `btc_etf` | none | Spot BTC ETF net flows, last 10 trading days (2W): `window`, `daily[{date,total,ibit,fbtc,verdict,src}]`, `summary{net,inflows,outflows,greenDays,redDays,avgDaily,ibitNet,fbtcNet,best,worst,wow,pressure,issuanceM,last,lastVerdict,tail}`, `score`, `label`, `method`, `source`, `updatedAt` |
| `btc_price` | none | Raw BTC/USDT 24h ticker: `lastPrice`, `priceChange`, `priceChangePercent`, `highPrice`, `lowPrice`, `volume`, `quoteVolume`, `bidPrice`, `askPrice`, `openTime`, `closeTime` |
| `btc_klines` | `interval` (`1m`,`5m`,`15m`,`30m`,`1h`,`4h`,`1d`,`1w`; default `1h`), `limit` (int **10–1000**, default 100) | `{symbol, interval, klines:[{t,o,h,l,c,v,ct,qv}]}` — ms timestamps; invalid limit returns JSON-RPC error `-32602` |
| `btc_forecast` | none | 24h Monte Carlo GBM forecast: `price`, `composite`, `emaCross`, `prediction{current, median, p10, p90, probUp, changePct, rangeLow, rangeHigh, confidence, path[25], method, disclaimer}` (5000 paths, 1h steps, EWMA vol) |

### How to call (curl)

```bash
MCP="https://btc-observer.ivanbenks7-e96.workers.dev/mcp"

# 1) Full snapshot (recommended first call for any general BTC question)
curl -s -X POST "$MCP" -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
  -H "mcp-protocol-version: 2025-06-18" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"btc_report","arguments":{"include_daily":true}}}'

# 2) ETF flows only (detailed)
curl -s -X POST "$MCP" -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
  -H "mcp-protocol-version: 2025-06-18" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"btc_etf","arguments":{}}}'

# 3) Price / forecast / klines
#    {"params":{"name":"btc_price","arguments":{}}}
#    {"params":{"name":"btc_forecast","arguments":{}}}
#    {"params":{"name":"btc_klines","arguments":{"interval":"4h","limit":50}}}
```

The tool result is `result.content[0].text` — a JSON string; parse it and summarise for the user.
For discovery: `{"jsonrpc":"2.0","id":0,"method":"tools/list","params":{}}`.

## How to read the numbers (from the engine, v1.1)

### Composite technical signal (1H)
Weighted vote of 20 indicators (`composite = Σ(score·weight)/Σ(weight)·100`, range −100…+100):

| Zone | Meaning |
|---|---|
| ≥ +60 | STRONG BULLISH |
| +25 … +60 | BULLISH |
| −25 … +25 | NEUTRAL (ranging) |
| −60 … −25 | BEARISH |
| ≤ −60 | STRONG BEARISH |

`confidence = 35 + |composite|·0.45 + min(ADX,50)·0.4`, ×0.8 if ADX < 20, cap 95%.
It is trust in the vote, **not** probability of going up.

### Long / Short dial (technicals + ETF)
- **SHORT 24H** = 0.65 · Composite(1H) + 0.35 · ETF score
- **LONG 1–3M** = 0.70 · Daily composite (`longTerm.score`) + 0.30 · ETF score
- **OVERALL** = 0.5 · SHORT + 0.5 · LONG
- Daily (`longTerm`) thresholds: ≥ +50 STRONG BULLISH · ≥ +20 BULLISH · > −20 NEUTRAL · > −50
  BEARISH · below STRONG BEARISH. Its 6 signals: Price vs EMA200 (1.5), EMA50 vs EMA200 (1.5),
  Daily RSI 14 (1.0), Daily MACD (1.2), 30D ROC (1.0), Daily ADX (1.0).
- **"SHORT" = short horizon (24h), not shorting.**

### 21 signals in `btc_report.signals` (name / weight)
1 Price vs EMA50 (1.2) · 2 EMA50 vs EMA200 — GOLDEN/DEATH (1.2) · 3 EMA20 slope (1.0) ·
4 MACD histogram (1.2) · 5 MACD vs zero (1.0) · 6 ADX/DI (1.0; ADX<25 → RANGE, 0) ·
7 RSI 14 (1.0; <30 OVERSOLD +1, >70 OVERBOUGHT −1, 50–70 +0.35, 30–50 −0.35) ·
8 Stochastic (0.8) · 9 CCI 20 (0.6) · 10 Williams %R (0.6) · 11 MFI 14 (0.6) · 12 ROC 12 (0.8) ·
13 Bollinger %B (0.7) · 14 OBV slope (0.8) · 15 VWAP 24h (0.6) · 16 Ichimoku (0.7) ·
17 Pivot (0.4) · 18 ATR 14 (0.5) · 19 BB Width (0.6; SQUEEZE +0.4) · 20 Volume Ratio (0.5) ·
21 EMA CROSS (weight 0 — context card: `emaCross.stack` like `20 > 50 < 200`, `lastEvent {dir, pair, t}`).

### 24h forecast (`prediction` / `btc_forecast`)
- `median` — middle of the distribution (not a "target"), `p10`/`p90` — 80% corridor
  (`rangeLow`/`rangeHigh`), `probUp` (0.50 = coin flip, ≥0.65 noticeable lean, `changePct`),
  `confidence = 30 + |composite|·0.4 + min(ADX,50)·0.4` cap 90%, `path` — 25 points hourly.
- Always present as a **corridor**, e.g. "80% corridor $45.4k–$48.1k, chance up 50%", never as a promise.
- `GET /api/forecast-accuracy` — daily self-audit (direction hit-rate, corridor calibration, MAE).

### Key levels (`levels`)
`fibonacci {high, low, levels{0, 0.236, 0.382, 0.5, 0.618, 0.786, 1}}`, `pivots {p, r1, s1, r2, s2,
r3, s3}`, `swing_highs[5]`, `swing_lows[5]`, `support`, `resistance`.

## ETF flows — the fundamental layer (detailed)

`btc_etf` / `btc_report.etf` = **US spot Bitcoin ETF net flows over the last 10 trading days (2W)**
from `cryptoetf.today` (Farside-style table, $M). Historical data, not a forecast.

- `window {start, end, days:10, label:"2W"}`
- `daily[{date, total, ibit, fbtc, verdict, src}]` — net flow per trading day in **$M**.
- `summary`:
  - `net` — sum of all days ($M) · `inflows` — sum of positive days · `outflows` — sum of negative days
  - `greenDays` / `redDays` — number of inflow / outflow days
  - `avgDaily` — average daily flow · `best {date,total}` / `worst {date,total}`
  - `ibitNet` (BlackRock) / `fbtcNet` (Fidelity) — totals for the two flagship funds; **their
    agreement matters more than the total** — large flows are moved by IBIT/FBTC, not the small-fund tail
  - `wow` — week over week: sum of last 5 days ÷ previous 5 (>1 → flows strengthening)
  - `issuanceM` — dollar value of new supply: miners/issuers release ~**450 BTC/day** (≈ `issuanceM` $M)
  - `pressure` — how many times the average ETF flow outweighs that daily issuance (e.g. 1.6× while
    outflows → demand shrinking faster than normal supply, fundamentally bearish)
  - `last {date,total,ibit,fbtc,verdict,src}`, `lastVerdict`, `tail[3]` — the last three daily totals
- **Per-day verdicts** (also the `verdict` field):
  - **FLASH-BUY** — total > 0 **and** IBIT > 0: inflow confirmed by BlackRock — real demand
  - **FLASH-FAKE** — total > 0 **but** IBIT < 0: the plus was made by small funds while BlackRock
    sold — a weak day
  - **YELLOW** — −250 ≤ total < 0: moderate outflow, background noise
  - **RED** — total < −250 $M: mass exit, heavy bearish pressure
  Note: `lastVerdict` can be FLASH-BUY on a single day (e.g. +$12.6M) while the 2W `net` stays deeply
  negative (e.g. −$334.9M) — always report **both** the 2-week net and the last day's verdict.
- `score` (−100…+100) and `label`: 70% = average flow relative to issuance, 30% = momentum
  (last 3 days vs previous 3); thresholds ±20 NEUTRAL, ±50 STRONG. It feeds both dial arcs
  (35% into SHORT 24H, 30% into LONG 1–3M).
- `method`, `disclaimer`, `source`, `updatedAt`, `upstreamUpdatedAt` (if `source`/stale data: say so).

### How to explain ETF flows to a user
1. 2W `net` + `inflows`/`outflows` + `greenDays`/`redDays` — the headline.
2. Who drove it: `ibitNet` vs `fbtcNet` (agreement = conviction).
3. Latest day: `lastVerdict` + numbers; what the verdict means (see table).
4. `wow` (accelerating or decaying?) and `pressure` vs 450 BTC/day issuance.
5. `score`/`label` and what it does to the dial (SHORT/LONG arcs).
6. One-line takeaway + disclaimer (not financial advice).

## Workflows / when to use which tool

| User asks | Call |
|---|---|
| "What's BTC doing?", "analyze bitcoin", "give me the full picture", "long or short?" | `btc_report` (first call, one request), then explain composite + dial + levels + forecast + ETF |
| "BTC price now", "24h change/high/low" | `btc_price` |
| "ETF flows", "IBIT", "how much went into Bitcoin ETFs", "institutional demand" | `btc_etf` (or `btc_report.etf`) |
| "Forecast", "where will BTC be tomorrow", "probability up" | `btc_forecast` |
| "Candles", "OHLCV", "4h chart data" | `btc_klines` (`interval`, `limit` 10–1000) |
| "Support/resistance", "fibonacci", "pivots" | `btc_report` → `levels` |
| "Is the model any good?" | `GET /api/forecast-accuracy` |

Read order for a full answer: **trend** (longTerm) → **impulse** (composite/SHORT) → **flows**
(ETF) → **levels** → **forecast corridor**. Strongest signal = all three layers agree. If they
disagree, say it is ranging / mixed and reduce conviction.
Recommended combos from the methodology: LONG green + SHORT red = bull-year local drawdown; LONG red +
SHORT green = bounce inside a bear trend (scalps only); both red = bear regime.

## Honesty rules

- This is **not financial advice** — always include a short disclaimer; never promise prices or
  returns; remember the "signal is a probability, not a promise".
- Use the numbers from the tool response (they are live); do not invent values; if a field is
  missing (`stale`, `upstreamUpdatedAt`, `trades24h: null`) say so.
- Quote units: price in USD, ETF flows and issuance in **$M**, volume in BTC, timestamps in ms UTC.
- The 24h forecast is a probabilistic GBM model (Monte Carlo) — present the P10–P90 corridor and
  `probUp`, never just the median.

## Links

- Dashboard (human UI): https://btc-observer.ivanbenks7-e96.workers.dev/
- Guide EN: https://btc-observer.ivanbenks7-e96.workers.dev/guide · RU: https://btc-observer.ivanbenks7-e96.workers.dev/guide-ru
- Quick facts for agents: https://btc-observer.ivanbenks7-e96.workers.dev/llms.txt
- Source: https://github.com/Matros777/BTC-OBSERVER
- Skill repo: https://github.com/Matros777/btc-observer-skill
