---
name: market-research-report
description: "Builds a market research dossier and turns it into a sourced report: structure, source table, key facts, calculations, risks. Use when one market document is needed, from competitor data to conclusions and recommendations. Keywords: market research, market report, research brief, due diligence."
license: MIT
---

# Market Research Report

## When to use
- competitors need to be analysed with numbers, not adjectives;
- a summary is being prepared for a partner, an investor or an internal decision;
- figures must land in a table that opens in Excel and can be checked;
- pull the numbers first, then draw conclusions — the script never invents data.

## Usage

```bash
python3 scripts/market_report.py --competitors comp.json --sizing sizing.json --trends trends.json --pricing pricing.json --plan plan.json --out report/
```
```bash
python3 scripts/market_report.py --competitors comp.json --json
```
```bash
python3 scripts/market_report.py --demo
```

Full flag list: `python3 scripts/market_report.py --help`.
Demo (data is generated inside, no files needed): `python3 scripts/market_report.py --demo`.
Self-test: `python3 scripts/market_report.py --self-test`.

## What it does

- Summary table of metrics with the source noted per row
- Cross-cutting findings: market share vs the median player, trend, price position, time to target
- Prioritised recommendations with a 'why'
- Risks block: from the plan plus own checks (price spread, volatility, missing sizing)
- Any block may be omitted — the report is assembled from what is present
- Markdown report ready for PDF conversion, plus TSV summaries
- Exit code 3 when there is nothing to assemble

## Input

The inputs are JSON exports (the same structures returned by the `--json` flag) of the skills:

- `competitor-deep-dive` → `--competitors`
- `market-sizing` → `--sizing`
- `demand-trends` → `--trends`
- `price-positioning` → `--pricing`
- `growth-plan-fast` → `--plan`

Typical run:

```
python3 scripts/competitor_deep_dive.py --input competitors.json --json > comp.json
python3 scripts/market_sizing.py --input market.json --json > sizing.json
python3 scripts/demand_trends.py --input demand.csv --json > trends.json
python3 scripts/price_positioning.py --input prices.json --json > pricing.json
python3 scripts/growth_plan_fast.py --input plan.json --json > plan.json
python3 scripts/market_report.py --competitors comp.json --sizing sizing.json \
    --trends trends.json --pricing pricing.json --plan plan.json --out report/
```

All blocks are optional: missing ones are simply left out, and the skip is reported on stderr.

## Output

report.md (summary, findings, recommendations, risks, data note), summary.tsv, findings.tsv, recommendations.tsv, risks.tsv

With `--out` a folder is created with TSV tables (tab separated, numbers in columns —
they open in Excel directly) and a Markdown report.


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Limitations
- The report does not recompute figures: it consolidates and interprets what the other skills computed. If a block is missing, the related conclusion line is skipped. No network access.
- Offline: standard library of Python 3.12 only, no network and no API keys.

## Exit codes
`0` — success, `1` — bad input, `2` — target not reached (growth plan), `3` — nothing to assemble (report).
