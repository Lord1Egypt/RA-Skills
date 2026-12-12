# market-range-forecaster: setup and details

## Install

```bash
docker pull psyb0t/market-range-forecaster
mkdir -p model
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/model:/model" psyb0t/market-range-forecaster check
```

The image holds the code only and runs as a non-root user. On first use it downloads `model.json`, `io_examples.json` and the ONNX file from huggingface.co into `/model` as plain files, with a `.revision` file naming the model version. With that directory mounted, later runs reuse the files and work offline. `--user` lets it write into the mounted directory as you; a run without the mount downloads again every time. A directory that holds `model.json` but no `.revision` (a model you trained) is used as it is, never overwritten.

## Preparing the bar files

Each file: `time,open,high,low,close,tick_volume`, one bar per row, oldest first. `time` is the bar's open time in Unix seconds as the broker's server shows it (not converted to UTC). `tick_volume` is the number of price updates in the bar; the model reads it, so it must not be all zeros.

History: more than 3,000 fifteen-minute bars, at least 1,000 hourly bars and 1,000 daily bars. The three files must cover the same period: the hourly file may lag by the current hour and the daily file by the current day, no more.

From MetaTrader 5, with its Python package (`pip install MetaTrader5`, Windows, terminal running and logged in). Starting at position 1 skips the bar still forming:

```python
import MetaTrader5 as mt5
import pandas as pd

symbol = "EURUSD"  # the name your broker uses; some add a suffix
if not mt5.initialize():
    raise SystemExit(f"MetaTrader 5 not reachable: {mt5.last_error()}")
for tf, name, n in ((mt5.TIMEFRAME_M15, "m15", 5000), (mt5.TIMEFRAME_H1, "h1", 2000), (mt5.TIMEFRAME_D1, "d1", 1500)):
    rates = mt5.copy_rates_from_pos(symbol, tf, 1, n)
    if rates is None:
        raise SystemExit(f"no {name} bars for {symbol}: {mt5.last_error()}")
    pd.DataFrame(rates)[["time", "open", "high", "low", "close", "tick_volume"]].to_csv(f"{name}.csv", index=False)
```

## The clock

The model was trained on server times on New York time + 7 hours, a common MetaTrader broker clock: 8:30 New York is 15:30 server time all year. `--clock` converts other clocks:

- `ny7`: already New York + 7 (switches daylight saving on US dates). The default.
- `eu_dst`: UTC+2 in winter and UTC+3 in summer, switching on EU dates (one hour behind New York + 7 for a few weeks in March and around November).
- `utc`, `utc+2`, `utc-5`, ...: a fixed offset from UTC (`utc+N` or `utc-N`), whole hours only.

MetaTrader shows the server time in Market Watch; its difference from UTC in January, mid-March and July identifies the rule. For any other clock (London time, for example), convert the times to UTC first and pass `--clock utc`. Daily bars built on another clock's day cover a different 24 hours than the model learned from; on a clock other than `ny7`, building the daily file from the 15-minute bars on the New York + 7 day is closer to what the model expects.

## Reading the forecasts

- Over the published model's last 12 months of testing, the real range came out above the likely range (`_mean`) 50% (hour), 50% (4 hours) and 46% (day) of the time, and above the limit (`_q90`) about 10% of the time, most often around the server day rollover. The model card has the scores by year and market.
- Windows are counted in bars. On a market that pauses for a few hours a day, 16 bars can span more than 4 hours of clock time.
- Text output (without `--json`) prints one line per bar with every value in ATR and in price, and a `[crosses the weekend, not tested: ...]` note when it applies.

Using them for stops and targets: a range spans both directions, so price reaches a distance in one direction far less often. Within the next 4 hours, price got the 4-hour likely range away from the entry 13% (above) and 16% (below) of the time, and the limit 2% and 4%. Stops and targets at these distances, entered at every bar with no entry signal, averaged about zero before costs; spread, fees and slippage come on top.

## Train your own

```bash
mkdir -p my-model
docker run --rm --user "$(id -u):$(id -g)" \
  -v "$PWD/my-bars:/bars:ro" \
  -v "$PWD/my-model:/my-model" \
  psyb0t/market-range-forecaster \
  train --bars /bars --out /my-model --clock ny7
```

- `my-bars/<market>__<broker>/{m15,h1,d1}.csv`, one directory per feed. The benchmark is fitted per market, across brokers.
- Training needs far more history than `predict`: per feed, 1,000 daily bars before the first training row, then more than a year of 15-minute bars, because the last 12 months are held out for scoring. Raise the counts in the export script above accordingly (for example 150,000 fifteen-minute bars, 40,000 hourly and 2,000 daily).
- `--clock` applies one rule to every feed; convert feeds whose clocks differ, or changed over the years, before training.
- It holds out the last 12 months, trains, calibrates each limit to 90% on held-aside rows, prints the last-12-months error against HAR-D and how often each limit held, checks the ONNX file against LightGBM, and writes `model.json`, the ONNX file, `io_examples.json` (for `check`) and `lightgbm/*.txt`.
- Clean the bars first: one wrong price spike or a stretch of missing bars teaches the model the wrong thing.
- `--user` lets it write to the mounted directory as you; without it the run stops with "cannot write ...".

Forecast with the trained model:

```bash
docker run --rm \
  -v "$PWD/bars:/bars:ro" \
  -v "$PWD/my-model:/my-model:ro" \
  psyb0t/market-range-forecaster \
  predict --m15 /bars/m15.csv --h1 /bars/h1.csv --d1 /bars/d1.csv --model-dir /my-model
```

## Error messages

### Exit codes

| Exit code | Meaning |
| --- | --- |
| `0` | success |
| `1` | `check` failed: the model did not reproduce its stored examples, or the inputs changed when later bars were removed |
| `2` | the bars, the model directory, the training input or the output directory cannot be used |
| `3` | the model could not be downloaded or written |

Any other failure is a bug and ends with a Python traceback; report it.

### Messages

`predict` and `check`:

| Message | Cause |
| --- | --- |
| `<file>: no such file` | the path after `--m15`, `--h1` or `--d1` does not exist inside the mounted directory |
| `<file>: not a readable CSV file (...)` | an empty or broken file |
| `<file>: missing columns [...]` | the CSV lacks one of the six columns |
| `<file>: time must be Unix seconds (a whole number), not ...` | dates as text instead of Unix seconds |
| `unknown clock '...': use ny7, eu_dst, utc or utc+N with whole hours` | bad `--clock` value (lowercase only) |
| `M15: 2000 bars given, at least 3001 needed` (or H1, D1) | not enough history |
| `D1: bars are usually 900 seconds apart, expected 86400: wrong file, timeframe or time unit?` | the files are swapped |
| `M15: tick_volume is zero on the last 50 bars; the model needs the tick count` | the export dropped tick volume |
| `H1 ends at ... but N M15 bars come after its last bar closed: refresh it, it must cover the same period` | the hourly or daily file is stale |
| `the last bar is missing inputs [...]: give more history or check the bars` | a gap or a bad bar near the end |
| `.../io_examples.json: no stored examples to check the model against` | `check` on a model directory without stored examples |
| `... model.json lists other inputs than this version of the code computes; use a model made with this version` | a model trained with another version of the code |
| `argument --last: must be 1 or more, not 0` | `--last` below 1 |
| `cannot download https://huggingface.co/...: ...` | no network, or Hugging Face unreachable |
| `cannot write ...: mount a writable directory for the model (in Docker, add --user ...)` | the model directory is not writable |
| `... holds a model you trained (model.json without .revision); download the published model into another directory` | Python `download_model` pointed at a self-trained model |

`train`:

| Message | Cause |
| --- | --- |
| `<dir>: no feed directories (<market>__<broker>/ with m15.csv, h1.csv, d1.csv)` | `--bars` has no feed subdirectories |
| any of the bar messages above, for one feed's files | a feed's files cannot be used |
| `no rows before the last 12 months: give more history` | every feed needs 1,000 daily bars before its first row and more than a year of 15-minute bars |
| `cannot write ...: in Docker, run with --user "$(id -u):$(id -g)" and a writable mount` | the output directory is not writable (or mounted read-only); checked before training starts |
| `the ONNX file does not match LightGBM (difference ...)` | the exported file gives other numbers than the trees; report it |
