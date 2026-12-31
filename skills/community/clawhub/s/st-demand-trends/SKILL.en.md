---
name: demand-trends
description: "Demand and trend analysis over a data series: least-squares linear trend, seasonality by cycle position, deviation of actual from trend, volatility and a forecast for several periods ahead with a seasonal correction. Works offline."
license: MIT
---

# Demand Trends

## When to use
- competitors need to be analysed with numbers, not adjectives;
- a summary is being prepared for a partner, an investor or an internal decision;
- figures must land in a table that opens in Excel and can be checked;
- pull the numbers first, then draw conclusions — the script never invents data.

## Usage

```bash
python3 scripts/demand_trends.py --input demand.csv
```
```bash
python3 scripts/demand_trends.py --input demand.json --cycle 4 --forecast 3 --out trends/
```
```bash
python3 scripts/demand_trends.py --input demand.csv --json
```
```bash
python3 scripts/demand_trends.py --demo
```

Full flag list: `python3 scripts/demand_trends.py --help`.
Demo (data is generated inside, no files needed): `python3 scripts/demand_trends.py --demo`.
Self-test: `python3 scripts/demand_trends.py --self-test`.

## What it does

- Least-squares trend with per-period slope
- Seasonality: mean deviation by position in the cycle (length is configurable)
- Deviation of actual from trend in absolute and percent terms
- Index vs average and seasonal index per period
- Volatility and mean absolute deviation
- Forecast for N periods: trend plus seasonal correction
- Series table in TSV: actual, trend, deviations, indices

## Input

CSV:

```
period,value
2026-01,82
2026-02,96
```

JSON:

```
{"series": [{"period": "2026-01", "value": 82},
            {"period": "2026-02", "value": 96}]}
```

or `{"periods": [...], "values": [...]}`.

`--cycle` — seasonal cycle length (default 4), `--forecast` — number of periods to forecast.

## Output

report.md (metrics, series, forecast, conclusions), series.tsv, forecast.tsv, seasonality.tsv

With `--out` a folder is created with TSV tables (tab separated, numbers in columns —
they open in Excel directly) and a Markdown report.


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Limitations
- The forecast is a linear extrapolation with a seasonal correction. It does not capture market breaks, new competitors or regulatory changes. No network access.
- Offline: standard library of Python 3.12 only, no network and no API keys.

## Exit codes
`0` — success, `1` — bad input, `2` — target not reached (growth plan), `3` — nothing to assemble (report).
