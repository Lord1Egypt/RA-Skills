---
name: anomaly-scan
description: Ищет аномалии в CSV: выбросы в числовых колонках, редкие значения, пропуски, дубликаты строк и несогласованные форматы. Use it for tasks from the "Данные и аналитика" block.
license: MIT
---

# Сканер аномалий (anomaly-scan)

## When to use

- выгрузка из CRM или кабинета содержит мусор и выбросы
- нужно понять, какие строки требуют ручной проверки
- подготовка данных к загрузке или анализу

## How to use

```bash
python3 scripts/anomaly_scan.py --file data.csv --out suspicious.csv
```

```bash
python3 scripts/anomaly_scan.py --file data.csv --json
```

```bash
python3 scripts/anomaly_scan.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| поиск выбросов по межквартильному размаху и по среднему/стандартному отклонению | implemented |
| подсчёт пропусков и уникальных значений по колонкам | implemented |
| поиск дубликатов строк | implemented |
| поиск смешанных форматов дат и чисел в одной колонке | implemented |
| выгрузка подозрительных строк в отдельный CSV | implemented |


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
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

- работает с CSV в кодировке UTF-8 и разделителем по умолчанию «;» или «,»
- статистические пороги задаются вручную
- не определяет тип ошибки в датах и суммах

Portfolio block: data — Данные и аналитика.
