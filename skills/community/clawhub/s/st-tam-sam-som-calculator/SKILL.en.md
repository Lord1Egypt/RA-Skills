---
name: tam-sam-som-calculator
description: "Market sizing in three layers (TAM / SAM / SOM) from input data: customer count, average check, purchase frequency, reachable pool and target share. Produces a step-by-step calculation table, a channel split, a monthly plan, an assumptions table and conclusions. Works offline."
license: MIT
---

# Market Sizing

## When to use
- competitors need to be analysed with numbers, not adjectives;
- a summary is being prepared for a partner, an investor or an internal decision;
- figures must land in a table that opens in Excel and can be checked;
- pull the numbers first, then draw conclusions — the script never invents data.

## Usage

```bash
python3 scripts/market_sizing.py --input market.json
```
```bash
python3 scripts/market_sizing.py --input market.csv --out sizing/
```
```bash
python3 scripts/market_sizing.py --input market.json --json
```
```bash
python3 scripts/market_sizing.py --demo
```

Full flag list: `python3 scripts/market_sizing.py --help`.
Demo (data is generated inside, no files needed): `python3 scripts/market_sizing.py --demo`.
Self-test: `python3 scripts/market_sizing.py --self-test`.

## What it does

- TAM from customer count, average check and purchase frequency
- SAM from the reachable customer pool
- SOM from the target share of SAM
- Step-by-step calculation table: formula and value per step
- SOM split by channel: share, per year, per month, customers needed
- Monthly plan breakdown with accumulation
- Assumptions table — what exactly is baked into the numbers

## Input

JSON:

```
{
  "market": "services segment",
  "clients_total": 120000,
  "clients_reachable": 45000,
  "avg_check": 85000,
  "frequency": 1.4,
  "target_share_pct": 3.0,
  "horizon_months": 12,
  "channels": [{"name": "site", "share_pct": 55},
               {"name": "partners", "share_pct": 30},
               {"name": "direct", "share_pct": 15}]
}
```

CSV: the same fields in one row, channels as `site:55;partners:30;direct:15`.

Formulas: `TAM = clients_total * avg_check * frequency`, `SAM = clients_reachable * avg_check * frequency`,
`SOM = SAM * target_share_pct / 100`.

## Output

report.md (summary, calculation, channels, assumptions, conclusions), sizing.tsv, channels.tsv, months.tsv, assumptions.tsv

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
- The estimate relies only on the supplied assumptions. If the reachable pool is missing it equals the total customer count. No network access.
- Offline: standard library of Python 3.12 only, no network and no API keys.

## Exit codes
`0` — success, `1` — bad input, `2` — target not reached (growth plan), `3` — nothing to assemble (report).
