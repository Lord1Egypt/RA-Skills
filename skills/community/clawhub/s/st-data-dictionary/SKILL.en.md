---
name: data-dictionary
description: Builds a data dictionary for a CSV: column types, range and average, missing values, uniqueness and most frequent values. Use it in the "Данные и аналитика" block for the "Data Dictionary — CSV data dictionary" task on local files.
license: MIT
---

# Data Dictionary — CSV data dictionary

## When to use

- a task from the "Данные и аналитика" block: data dictionary — csv data dictionary;
- the input is a local file, no network or API keys needed;
- you need a clear report and an exit code, not a black box.

## Usage

```bash
python3 scripts/data_dictionary.py --input data.csv
```
```bash
python3 scripts/data_dictionary.py --input data.csv --json
```
```bash
python3 scripts/data_dictionary.py --input data.csv --out dict.json
```

```bash
python3 scripts/data_dictionary.py --demo
```

```bash
python3 scripts/data_dictionary.py --self-test
```

## What it does

- определение типа колонки: int, float, money, date, bool, text
- минимум, максимум, среднее по числовым колонкам
- доля и количество пропусков, число уникальных значений
- частые значения и список пустых колонок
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

- Типы определяются по regex-правилам, а не по схеме базы.
- Разделитель определяется автоматически.
- Пустые колонки помечаются, но не исключаются.
