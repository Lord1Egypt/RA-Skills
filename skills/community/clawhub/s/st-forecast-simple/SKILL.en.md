---
name: forecast-simple
description: Builds a simple forecast from a numeric CSV series: linear trend, moving average, exponential smoothing, confidence band and backtest error. Use it in the "Данные и аналитика" block for the "Forecast Simple — time series forecast" task on local files.
license: MIT
---

# Forecast Simple — time series forecast

## When to use

- a task from the "Данные и аналитика" block: forecast simple — time series forecast;
- the input is a local file, no network or API keys needed;
- you need a clear report and an exit code, not a black box.

## Usage

```bash
python3 scripts/forecast_simple.py --input data.csv --column revenue --periods 3
```
```bash
python3 scripts/forecast_simple.py --input data.csv --column revenue --method moving --window 3 --json
```
```bash
python3 scripts/forecast_simple.py --input data.csv --column revenue --out forecast.json
```

```bash
python3 scripts/forecast_simple.py --demo
```

```bash
python3 scripts/forecast_simple.py --self-test
```

## What it does

- методы: linear (МНК), moving (скользящее среднее), exp (сглаживание)
- доверительный интервал для линейного тренда
- MAPE на отложенной выборке (последние две точки)
- вывод в JSON и запись в файл


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

- `0` — success, output produced;
- `1` — input error (missing file, wrong arguments);
- `2` — problems found in the data or input (depends on the skill).

## Limitations

- Нужно минимум 3 числовые точки, иначе код выхода 2.
- Сезонность и внешние факторы не учитываются.
- Разделитель CSV определяется автоматически (';' или ',').
