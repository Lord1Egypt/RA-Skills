---
name: xlsx-formulas
description: Создаёт XLSX-файл с таблицей, итоговыми строками и формулами без внешних библиотек и проверяет, что формулы в книге считаются логически. Use it for tasks from the "Документы и отчёты" block.
license: MIT
---

# Формулы в XLSX (xlsx-formulas)

## When to use

- нужно отдать клиенту файл с живыми формулами, а не готовыми числами
- хочется проверить логику итогов до отправки
- собирается простая смета или расчёт из CSV

## How to use

```bash
python3 scripts/xlsx_formulas.py --input data.csv --out book.xlsx
```

```bash
python3 scripts/xlsx_formulas.py --input data.csv --out book.xlsx --check
```

```bash
python3 scripts/xlsx_formulas.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| запись .xlsx средствами стандартной библиотеки (zipfile + XML) | implemented |
| лист с данными из CSV | implemented |
| формулы SUM, AVERAGE, MIN, MAX, IF | implemented |
| выгрузка списка формул книги для проверки | implemented |
| разбор формул и проверка ссылок на диапазоны | implemented |


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | success |
| 1 | bad input or missing file |
| 2 | problems found |

## Limits

- поддерживается простой набор формул: SUM, AVERAGE, MIN, MAX, IF
- оформление минимальное: нет цветов и графиков
- вычисление значений формул не выполняется — проверяется только структура

Portfolio block: docs — Документы и отчёты.
