---
name: competitor-deep-dive
description: "Deep competitor analysis: reads a CSV or JSON export (revenue, prices, channels, volume, market share) and builds comparable TSV tables for Excel, market shares, period dynamics, deviations from the market median and a separate block of numeric conclusions. Works offline."
license: MIT
---

# Competitor Deep Dive

## When to use
- competitors need to be analysed with numbers, not adjectives;
- a summary is being prepared for a partner, an investor or an internal decision;
- figures must land in a table that opens in Excel and can be checked;
- pull the numbers first, then draw conclusions — the script never invents data.

## Usage

```bash
python3 scripts/competitor_deep_dive.py --input competitors.csv
```
```bash
python3 scripts/competitor_deep_dive.py --input competitors.json --out report/
```
```bash
python3 scripts/competitor_deep_dive.py --input competitors.csv --json
```
```bash
python3 scripts/competitor_deep_dive.py --demo
```

Full flag list: `python3 scripts/competitor_deep_dive.py --help`.
Demo (data is generated inside, no files needed): `python3 scripts/competitor_deep_dive.py --demo`.
Self-test: `python3 scripts/competitor_deep_dive.py --self-test`.

## What it does

- Unified input normalisation: long-format CSV and JSON
- Summary table: revenue, growth, price, price index, volume, share
- Dynamics per period with growth vs previous period and index vs first
- Deviations from market median: revenue, price, volume, share in pp
- Price index (median = 100) and automatic price tiers
- TSV tables: plain numbers, open in Excel without setup
- Numeric conclusions as a separate conclusions.md file

## Input

CSV (long format, one row per competitor and period):

```
name,period,revenue,price,volume,channels,share
Alpha,2026-Q1,1200,145,830,site;retail,28.4
Alpha,2026-Q2,1380,145,910,site;retail,28.4
Beta,2026-Q1,980,132,640,site,19.1
```

JSON:

```
{
  "periods": ["2026-Q1", "2026-Q2"],
  "competitors": [
    {"name": "Alpha", "revenue": {"2026-Q1": 1200, "2026-Q2": 1380},
     "price": 145, "volume": 830, "channels": ["site", "retail"], "share": 28.4}
  ]
}
```

Numbers are read in any notation: `145`, `1 450`, `1.45`. Share is in percent.

## Output

report.md (summary and conclusions), competitors.tsv, dynamics.tsv, medians.tsv, conclusions.md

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
- Data comes only from the supplied file: no network, nothing is fetched. With fewer than two competitors the median is computed from available values. Shares without an explicit share field are computed from revenue.
- Offline: standard library of Python 3.12 only, no network and no API keys.

## Exit codes
`0` — success, `1` — bad input, `2` — target not reached (growth plan), `3` — nothing to assemble (report).
