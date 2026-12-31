---
name: cohort
description: Считает когорты по дате регистрации и удержание по периодам: таблица «месяц когорты × период» с долями активных. Use it for tasks from the "Данные и аналитика" block.
license: MIT
---

# Когорты (лайт) (cohort-lite)

## When to use

- есть выгрузка с датой регистрации и датой активности
- нужно понять, удерживаются ли новые пользователи после первого месяца
- готовится короткий раздел отчёта по удержанию

## How to use

```bash
python3 scripts/cohort_lite.py --file users.csv --registration reg_date --activity activity_date
```

```bash
python3 scripts/cohort_lite.py --file users.csv --registration reg_date --activity activity_date --out cohort.csv
```

```bash
python3 scripts/cohort_lite.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| определение когорты по месяцу регистрации | implemented |
| расчёт удержания по периодам (день/неделя/месяц на выбор) | implemented |
| таблица в Markdown и в CSV | implemented |
| средние и итоговые доли по строкам и столбцам | implemented |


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

- данные должны содержать дату регистрации и дату активности или признак активности
- не учитывает когорты без активности — они идут отдельной строкой
- периоды только целые, без скользящих окон

Portfolio block: data — Данные и аналитика.
