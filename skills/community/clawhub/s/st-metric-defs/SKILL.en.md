---
name: metric-defs
description: Parses a CSV table and proposes a metric dictionary: detects each column type (dates, money, percentages, numbers, flags, identifiers, text), counts missing, unique, min, max and average values, and suggests a metric name, aggregation and formula. Use before building reports. Works offline.
license: MIT
---

# Metric Defs — metric dictionary

## When to use

- описать метрики таблицы перед отчётом;
- найти колонки с неверным типом данных;
- получить черновик дашборда;

## Usage

```bash
python3 scripts/metric_defs.py --file data.csv
```
```bash
python3 scripts/metric_defs.py --file data.csv --out metrics.md
```
```bash
python3 scripts/metric_defs.py --demo
```

## What it does

- Классифицирует колонки: даты, деньги, проценты, числа, флаги, идентификаторы, текст
- Считает пропуски, уникальные значения, минимум, максимум и среднее
- Предлагает имя метрики, агрегацию (сумма, среднее, максимум) и формулу
- Отмечает колонки, где тип данных стоит проверить
- Выводит Markdown-словарь или JSON


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

0 — успех; 2 — в файле нет колонок; 1 — ошибка ввода

## Limitations

- Только стандартная библиотека Python 3.12
- Работает офлайн, без сети и API-ключей
- Определение типа эвристическое, его нужно подтвердить
