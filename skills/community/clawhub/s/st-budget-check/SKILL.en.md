---
name: budget-check
description: Compares planned vs actual budget from CSV: per-category variance, totals, overspend and underspend, Markdown report. Works offline, Python 3.12 standard library only.
license: MIT
---

# Budget Check — budget vs actual

## When to use

- compares planned vs actual budget from CSV: per-category variance, totals, overspend and underspend, Markdown report.

## Usage

```bash
python3 scripts/budget_check.py --input budget.csv --tolerance 5
```
```bash
python3 scripts/budget_check.py --input budget.csv --json --out report.json
```
```bash
python3 scripts/budget_check.py --demo
```

## What it does

- `-h, --help            show this help message and exit`
- `--input INPUT, -i INPUT`
- `--tolerance TOLERANCE, -t TOLERANCE`
- `--json`
- `--out OUT             файл для отчёта`
- `--demo`
- `--self-test`


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

0 — success; 1 — input error (file not found or wrong options); 2 — violations or overflow, when the skill checks them.

## Limitations

- Python 3.12 standard library only
- Runs offline, no network, no API keys
- Text analysis is statistical, no language model call

## Example data

See `examples/demo.md`.
