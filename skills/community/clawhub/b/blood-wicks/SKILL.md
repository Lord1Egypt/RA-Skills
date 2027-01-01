---
name: blood-wicks
description: "Compute technical indicators and Smart Money Concepts objects from OHLCV bars: moving averages, RSI, MACD, Bollinger, ADX, Ichimoku, VWAP, order blocks, fair value gaps, BOS/CHoCH, support and resistance, and last-bar summaries, 67 types in all. Runs as a stateless HTTP and MCP server or as a one-shot command-line tool in Docker. Use when the user has OHLC candlestick bars and wants indicator values computed from them. It computes numbers, not forecasts or trading signals."
homepage: https://psyb0t.github.io/blood-wicks/
user-invocable: true
permissions:
  shell: runs `docker run` or `docker compose` to start the container or compute once, and `curl` to call the server
  network: sends OHLCV bars to the HTTP and MCP API at BLOOD_WICKS_URL (default http://localhost:8000); `docker pull` uses Docker Hub; the server makes no outbound calls
  filesystem: the command-line form reads the bar and request files the user names; the server reads and writes no files
metadata:
  { "openclaw": { "primaryEnv": "BLOOD_WICKS_URL", "requires": { "bins": ["docker", "curl"] } } }
---

# blood-wicks

Bars in, the indicators you name out. No database, no market data, no opinions. blood-wicks is a port of wickworks with the same HTTP and MCP interface.

- **Trend:** SMA, EMA and 16 other moving averages, VWAP, Donchian, Ichimoku, Aroon, Vortex, ADX, supertrend, PSAR, chandelier exit.
- **Momentum:** RSI, MACD, Stochastic, StochRSI, MFI, CCI, Williams %R, ROC, MOM, TSI, TRIX, Ultimate Oscillator, Fisher.
- **Volatility:** ATR, NATR, Bollinger Bands, Keltner Channels, TTM Squeeze.
- **Volume:** OBV, AD, ADOSC, CMF, KVO.
- **Smart Money Concepts:** order blocks, fair value gaps (`fvg`/`fvgs`), BOS/CHoCH (`bosChoch`), swing levels, S/R levels, liquidity, retracements, sessions, previous-period high and low.
- **Summaries:** `price`, `levels`, `momentum`, `volume`, `position`, `slope`, `recentRange`.

Field names are camelCase and `NaN` becomes `null`. Bar times are UTC unix seconds.

To install and run it, see [references/setup.md](references/setup.md).

## Safety

- Every call is independent. The server stores nothing and has no destructive operations.
- There is no authentication. Keep the port on loopback, or behind a proxy that does authentication.
- Bars are sent only to the server at `BLOOD_WICKS_URL`. Point it at an instance you or a trusted operator run.
- A request carries at most `MAX_BARS` bars (default 5000); more gets 413.

## When to use

- The user has OHLCV bars and wants indicator or market-structure values.
- A dataset needs many indicator columns computed in one call.

## When not to use

- The user wants a forecast, a signal or a buy or sell opinion.
- There are no bars. blood-wicks has no market data feed.

## One-shot computation

For a single file, no server is needed:

```bash
docker run --rm -i psyb0t/blood-wicks:v0.1.1@sha256:6c5554e5607f9cffc0607edc8681694d33d93903632c7816b2c70fe3d187f1f0 compute - \
  --indicators '{"rsi":true,"macd":true}' < bars.csv
```

`bars.csv` has a header row with `time`, `open`, `high`, `low`, `close` and optionally `volume`, oldest bar first. A file holding a JSON request body works too. Errors go to stderr as JSON with `error` and `message`, and the exit status is 1. More in the [command line guide](https://psyb0t.github.io/blood-wicks/cli/).

## Server: POST /

```bash
export BLOOD_WICKS_URL="${BLOOD_WICKS_URL:-http://localhost:8000}"

curl -s "$BLOOD_WICKS_URL/health"

curl -s -X POST "$BLOOD_WICKS_URL/" \
  -H 'Content-Type: application/json' \
  -d @request.json
```

`request.json`:

```json
{
  "symbol": "SYMBOL_X",
  "timeframe": "H1",
  "bars": [
    {
      "time": 1700000000,
      "open": 100,
      "high": 102,
      "low": 99,
      "close": 101,
      "volume": 1200
    }
  ],
  "indicators": {
    "rsi": true,
    "rsi21": {
      "type": "rsi",
      "length": 21
    }
  }
}
```

The `bars` array shows one bar to keep the example short. This request needs at least 22 bars, which is what `rsi21` asks for.

- `bars`: oldest first, `time` strictly increasing, `volume` required. No other bar fields.
- `indicators`: output name to spec. `true` runs the type named by the key with defaults; an object sets parameters; `type` runs a type under your own output name.
- `symbol` and `timeframe` are labels echoed back. Nothing is resampled.

The response is `symbol`, `timeframe`, `candles` and one entry per requested output. `GET /metadata` describes every output path.

For backtests, request `orderBlocks`, `fvg`, `bosChoch` and `swingLevels` with `{"history": true}` and at each bar keep only objects whose `confirmedAt` is at or before it.

## Indicator names

```text
ad, adosc, adx, alma, aroon, atr, bbands, bosChoch, cci, chandelierExit, cmf,
dema, donchian, ema, fisher, fvg, fvgs, fwma, hma, ichimoku, jma, kama, kc, kvo,
levels, linreg, liquidity, macd, mfi, mom, momentum, natr, obv, orderBlocks,
position, previousHighLow, price, psar, recentRange, retracements, rma, roc, rsi,
sessions, sinwma, slope, sma, squeeze, srLevels, stoch, stochrsi, supertrend,
swingLevels, swma, t3, tema, trima, trix, tsi, uo, volume, vortex, vwap, vwma,
willr, wma, zlma
```

Parameters and defaults are in the [indicator reference](https://psyb0t.github.io/blood-wicks/indicators.md) and [SMC page](https://psyb0t.github.io/blood-wicks/smc.md).

## MCP

The same server answers MCP over streamable HTTP at `/mcp`, stateless, with the tools `health`, `list_indicators`, `metadata` and `compute`. The server name it reports is `wickworks`.

```bash
claude mcp add --transport http blood-wicks "$BLOOD_WICKS_URL/mcp"

curl -s "$BLOOD_WICKS_URL/mcp" \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
      "name": "list_indicators",
      "arguments": {}
    }
  }'
```

## Errors

| Status | Meaning | What to do |
| --- | --- | --- |
| 400 `insufficient_bars` | `detail.deficits` lists every short output | Send at least the largest `required` |
| 400 other | Unknown type, bad parameter, empty `bars` or `indicators` | Fix the field named in `detail` |
| 413 | Too many bars or too large a body | Send fewer bars or raise `MAX_BARS` |
| 422 | The body is malformed or `Content-Type: application/json` is missing; each `detail` entry's `loc` names the field | Fix the data or the header |
| 500 | An indicator failed, usually a length of 1 | Use a length of at least 2 |

A few types (`hma`, `tema`, `t3`, `kama`, `squeeze` and others) need more bars than the stated minimum before the last value is filled; see [warm-up past the minimum](https://psyb0t.github.io/blood-wicks/indicators.md#warm-up-past-the-minimum). Every message is listed in [troubleshooting](https://psyb0t.github.io/blood-wicks/troubleshooting.md).
