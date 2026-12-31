---
name: pivot
description: Builds a pivot table from CSV: rows, columns, sum/count/avg/min/max aggregation, totals and top-N rows. Use it in the "Данные и аналитика" block for the "Pivot Lite — pivot table from CSV" task on local files.
license: MIT
---

# Pivot Lite — pivot table from CSV

## When to use

- a task from the "Данные и аналитика" block: pivot lite — pivot table from csv;
- the input is a local file, no network or API keys needed;
- you need a clear report and an exit code, not a black box.

## Usage

```bash
python3 scripts/pivot_lite.py --input data.csv --rows region --values revenue --agg sum
```
```bash
python3 scripts/pivot_lite.py --input data.csv --rows region --cols quarter --values revenue --top 5
```
```bash
python3 scripts/pivot_lite.py --input data.csv --rows region --values revenue --json
```

```bash
python3 scripts/pivot_lite.py --demo
```

```bash
python3 scripts/pivot_lite.py --self-test
```

## What it does

- агрегации: sum, count, avg, min, max
- строки и столбцы задаются любыми колонками CSV
- итоги по строкам, по столбцам и общий итог
- top-N строк по итогу
- вывод в JSON


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** none — the skill writes nothing to disk;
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

- Нет внешних библиотек, только стандартная библиотека Python 3.12.
- Нечисловые значения пропускаются и считаются в skipped_rows.
- Значения с запятой читаются как числа, но колонки-даты не разбираются.
