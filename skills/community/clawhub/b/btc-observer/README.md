# BTC Observer — live Bitcoin ETF flows & long/short intelligence (free MCP for AI agents)

**Free, no-key MCP server that gives AI agents live BTC/USDT market data, 21 weighted technical
signals, a 24-hour Monte Carlo forecast, key levels and — its core — 2-week spot Bitcoin ETF net
flows (IBIT / FBTC, daily breakdown, pressure vs new supply, verdicts).**
Not financial advice — signals are probabilities, not promises.

![BTC Observer — cover](https://raw.githubusercontent.com/Matros777/btc-observer-skill/main/assets/cover.png)

## What it is

BTC Observer is a live Bitcoin market-intelligence dashboard with a public **Model Context
Protocol (MCP)** server and a plain JSON REST API. You can open the dashboard in a browser or let
an AI agent pull the same data with one tool call.

- **Dashboard:** https://btc-observer.ivanbenks7-e96.workers.dev/
- **MCP (for agents):** `https://btc-observer.ivanbenks7-e96.workers.dev/mcp` — streamable HTTP,
  no auth, no API key, stateless. Rate limit: 20 requests/min per IP.
- **REST API:** `/api/market`, `/api/etf`, `/api/klines?interval=1h&limit=500`, `/api/ticker`,
  `/api/forecast-accuracy`, `/healthz`
- **Full guide:** [EN](https://btc-observer.ivanbenks7-e96.workers.dev/guide) ·
  [RU](https://btc-observer.ivanbenks7-e96.workers.dev/guide-ru) ·
  [llms.txt](https://btc-observer.ivanbenks7-e96.workers.dev/llms.txt)

![BTC Observer — live dashboard](https://raw.githubusercontent.com/Matros777/btc-observer-skill/main/assets/dashboard.png)

## What you get — five MCP tools

| Tool | Arguments | What it returns |
|---|---|---|
| **`btc_report`** | `include_chart` (bool, default false — last 240 hourly candles + indicator series), `include_daily` (bool, default true — per-day ETF rows) | **Everything in one call:** price + 24h ticker, 28 indicators, 21 weighted signals, composite signal + confidence, EMA-cross state, 24h Monte Carlo forecast, key levels (Fibonacci, pivots, swing highs/lows, support/resistance), 2W ETF flows, long-term daily signal |
| **`btc_etf`** | none | **Spot BTC ETF net flows, last 10 trading days (2W):** window, daily rows (date, total, IBIT, FBTC, verdict), summary (net, inflows, outflows, green/red days, avg/day, IBIT net, FBTC net, best/worst day, WoW, pressure, issuance, last day + verdict, last-3 tail), score, label, method, source |
| **`btc_price`** | none | Raw BTC/USDT 24h ticker: last price, change and %, 24h high/low, volume, quote volume, bid/ask, open/close time |
| **`btc_klines`** | `interval` = `1m` `5m` `15m` `30m` `1h` `4h` `1d` `1w` (default `1h`) · `limit` = 10–1000 (default 100) | OHLCV candles: `t, o, h, l, c, v, ct, qv` (millisecond timestamps) |
| **`btc_forecast`** | none | 24h Monte Carlo GBM forecast: median, P10/P90 corridor, probability up, change %, confidence, 25-point path, plus composite and EMA-cross context |

Typical call (any HTTP client; the result is `result.content[0].text` — JSON):

```bash
curl -s -X POST "https://btc-observer.ivanbenks7-e96.workers.dev/mcp" \
  -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
  -H "mcp-protocol-version: 2025-06-18" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"btc_report","arguments":{}}}'
```

## Core feature — Spot Bitcoin ETF flows (2W)

This is the heaviest fundamental layer of the dashboard: **where US spot Bitcoin ETF money moved
over the last 10 trading days**, in millions of dollars ($M), from `cryptoetf.today`
(Farside-style public table). The MCP tool `btc_etf` (and `btc_report.etf`) returns:

### Headline numbers (`summary`)
- **`net`** — total net flow over 2 weeks: `+` dollars coming in, `−` going out.
- **`inflows` / `outflows`** — sums of positive and negative days separately (how thick each side is).
- **`greenDays` / `redDays`** — count of inflow days vs outflow days.
- **`avgDaily`** — average net flow per trading day.
- **`best {date, total}` / `worst {date, total}`** — the biggest inflow and outflow days.
- **`ibitNet` / `fbtcNet`** — totals for the two flagship funds: **BlackRock (IBIT)** and
  **Fidelity (FBTC)**. Their agreement matters more than the overall total — the giants move the
  market, not the small-fund tail.
- **`wow`** — week over week: sum of the last 5 days ÷ the previous 5 (>1 = flows strengthening,
  <0 = momentum fading or reversing).
- **`issuanceM`** — the dollar value of new BTC supply: miners and issuers release roughly
  **450 BTC per day** onto the market.
- **`pressure`** — how many times the average ETF flow outweighs that daily issuance. E.g.
  `1.6×` during outflows means demand is shrinking 1.6 times faster than fresh supply would
  require — fundamentally bearish; `2×+` on inflows means ETFs absorb supply twice over.
- **`last {date, total, ibit, fbtc, verdict, src}`**, **`lastVerdict`** and **`tail`** (last three
  daily totals) — what happened on the most recent trading day.

### Daily rows (`daily[]`)
Each trading day returns `date`, `total` ($M), `ibit` ($M), `fbtc` ($M), `verdict` and `src`.
The `verdict` is a simple rule-based tag:

| Verdict | Condition | Meaning |
|---|---|---|
| **FLASH-BUY** | `total > 0` **and** `ibit > 0` | Inflow confirmed by BlackRock — real demand |
| **FLASH-FAKE** | `total > 0` **but** `ibit < 0` | The plus was made by small funds while BlackRock sold — a weak day |
| **YELLOW** | `−250 ≤ total < 0` | Moderate outflow — background noise, not a signal |
| **RED** | `total < −250 $M` | Mass exit — heavy bearish pressure |

**How to read the combination:** a single **FLASH-BUY** day (say +$12.6M) with a deeply negative
2-week **net** (say −$334.9M, 4 green vs 6 red days) means a pause in outflows, not a turnaround —
always report both the 2-week net and the last day's verdict.

### ETF score (`score`, `label`)
`−100 … +100`, labeled like the technical composite (±20 NEUTRAL, ±50 STRONG). It is computed as
**70% average flow relative to daily issuance + 30% momentum** (last 3 days vs the previous 3) and
feeds **both** dial arcs: 35% into the short-horizon signal and 30% into the long-term signal.

### Reliability
ETF data is pulled from `cryptoetf.today`; if upstream is down, the edge serves the last good
snapshot (up to 30 days, flagged `stale`/by `updatedAt`). It is historical data — **not a forecast**.

## Technical layer — composite signal, dial, 21 signals

**Composite signal (1H):** weighted vote of 20 indicators, `Σ(score·weight)/Σ(weight)·100`, range
−100…+100. Zones: **≥ +60** STRONG BULLISH · **+25…+60** BULLISH · **−25…+25** NEUTRAL ·
**−60…−25** BEARISH · **≤ −60** STRONG BEARISH.
**Confidence** = `35 + |composite|·0.45 + min(ADX,50)·0.4` (×0.8 when ADX < 20, cap 95%) — trust in
the vote, not probability of going up.

**Long / Short dial** (technicals + ETF):
- **SHORT 24H** = `0.65 · Composite(1H) + 0.35 · ETF score`
- **LONG 1–3M** = `0.70 · Daily composite + 0.30 · ETF score`
- **OVERALL** = `0.5 · SHORT + 0.5 · LONG`
- Daily layer (`longTerm`): Price vs EMA200 (weight 1.5), EMA50 vs EMA200 (1.5), Daily RSI 14 (1),
  Daily MACD (1.2), 30D ROC (1), Daily ADX (1). Thresholds: ≥ +50 STRONG BULLISH · ≥ +20 BULLISH ·
  > −20 NEUTRAL · > −50 BEARISH · below — STRONG BEARISH. ("SHORT" = short horizon, not shorting.)

**21 signals in `btc_report.signals`** (each has `name, value, signal, score, weight, note`):
Price vs EMA50 (1.2) · EMA50 vs EMA200 GOLDEN/DEATH (1.2) · EMA20 slope (1.0) · MACD histogram
(1.2) · MACD vs zero (1.0) · ADX/DI (1.0; RANGE when ADX<25) · RSI 14 (1.0; <30 oversold +1,
>70 overbought −1, 50–70 +0.35, 30–50 −0.35) · Stochastic (0.8) · CCI 20 (0.6) · Williams %R
(0.6) · MFI 14 (0.6) · ROC 12 (0.8) · Bollinger %B (0.7) · OBV slope (0.8) · VWAP 24h (0.6) ·
Ichimoku (0.7) · Pivot (0.4) · ATR 14 (0.5) · BB Width (0.6; SQUEEZE +0.4) · Volume Ratio (0.5) ·
EMA CROSS (weight 0 — context: stack like `20 > 50 < 200` and last event).

**Indicators block** (28 values): ema20/50/200, rsi14, macd, macd_signal, macd_hist, bb_upper/mid/
lower, bb_percent_b, bb_width, atr14, stoch_k/d, adx, plus_di/minus_di, obv, vwap24, cci20,
williams_r, mfi14, roc12, tenkan, kijun, senkou_a, senkou_b.

## 24h forecast — Monte Carlo GBM

- **median** — the centre of the distribution (not a price target); **p10 / p90** — the 80% corridor
  (`rangeLow` / `rangeHigh`), the honest measure of uncertainty; **probUp** — share of simulated
  paths ending above spot (0.50 = coin flip, ≥0.65 = noticeable lean); **confidence** =
  `30 + |composite|·0.4 + min(ADX,50)·0.4`, cap 90%; `path` — 25 hourly points.
- Method field: *Monte Carlo GBM · 5000 paths · 1h steps · 24h horizon · EWMA vol*.
- The dashboard also keeps a public **Forecast Scoreboard** — every day at 09:00 UTC it snapshots
  its own 24h forecast and compares with the actual close (direction hit-rate, P10–P90 corridor
  calibration, median error). Raw data: `GET /api/forecast-accuracy`.
- Read it as a corridor, never as a promise: "80% corridor $45.4k–$48.1k, chance up 50%".

## Key levels (`levels`)

Fibonacci retracement (`0, 0.236, 0.382, 0.5, 0.618, 0.786, 1` between the swing low/high),
classic pivot points (`p, r1–r3, s1–s3`), `swing_highs[5]`, `swing_lows[5]`, `support`,
`resistance`.

## Data sources & freshness

- **Market:** MEXC public API (Binance-compatible) with Binance fallback; dashboard refreshes
  about every 60 s (30 s cache). Every response has `updatedAt` (ms UTC).
- **ETF flows:** `cryptoetf.today` (Farside-style table), 10 trading days; fallback = last good
  snapshot from edge cache (up to 30 days, flagged).
- **Forecast:** probabilistic GBM Monte Carlo model — not a guarantee.

## Limitations & honesty

- **Not financial advice.** Signals are probabilities; always use a stop-loss and position sizing
  by risk.
- Signals can disagree (e.g. a neutral 1H composite and a strongly bearish daily trend) — when
  trend, impulse and flows do not align, the market is usually ranging: reduce conviction.
- ETF numbers are **US spot BTC ETF net flows in $M**; a single green day does not reverse a
  negative 2-week trend.
- The MCP server is rate-limited at **20 requests/min per IP**; prefer one `btc_report` call over
  many tool calls.
- `btc_klines` requires `limit` between 10 and 1000 (otherwise JSON-RPC error `-32602`).

## For AI agents

Install this skill in OpenClaw (ClawHub: `matros777/btc-observer`) — `SKILL.md` walks the agent
through the MCP endpoint, every tool and argument, the formulas and verdict rules, and how to
summarise an answer for a human. The full technical guide is at
[`/guide`](https://btc-observer.ivanbenks7-e96.workers.dev/guide) (EN) and
[`/guide-ru`](https://btc-observer.ivanbenks7-e96.workers.dev/guide-ru) (RU).

---

## По-русски (кратко)

**BTC Observer** — бесплатный MCP-сервер без ключей: живая цена BTC/USDT, 21 взвешенный
технический сигнал, композитный лонг/шорт-сигнал, прогноз Монте-Карло на 24 часа, ключевые уровни
(Фибоначчи, пивоты, свинг-хаи/лоу, поддержка/сопротивление) и главное — **потоки спотовых
биткоин-ETF за 10 торговых дней (2 недели)**: дневная разбивка (total, IBIT, FBTC, вердикт),
нетто/притоки/оттоки, зелёные/красные дни, IBIT и FBTC по отдельности, WoW, давление против
эмиссии (~450 BTC/день), последний день и его вердикт, счёт и метка ETF.
Вердикты дня: **FLASH-BUY** (total>0 и IBIT>0 — реальный спрос), **FLASH-FAKE** (total>0, но
IBIT<0 — плюс сделали мелкие фонды), **YELLOW** (−250≤total<0 — шум), **RED** (total<−250 $M —
массовый выход). ETF-счёт (70% поток против эмиссии + 30% моментум) идёт в обе стрелки: 35% в
SHORT 24H, 30% в LONG 1–3M. Инструменты: `btc_report`, `btc_etf`, `btc_price`, `btc_klines`,
`btc_forecast`. Эндпоинт: `https://btc-observer.ivanbenks7-e96.workers.dev/mcp` (streamable HTTP,
без авторизации, лимит 20 запросов/мин на IP). Не финансовая рекомендация.

- Дашборд: https://btc-observer.ivanbenks7-e96.workers.dev/
- Гайд RU: https://btc-observer.ivanbenks7-e96.workers.dev/guide-ru
- Исходники: https://github.com/Matros777/BTC-OBSERVER

*Not financial advice. ETF flows are historical data, not a forecast. Forecasts are probabilistic and can be wrong.*
