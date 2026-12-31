---
name: survey-parse
description: Разбирает анкеты из CSV или JSONL: нормализует ответы (да/нет, 1/0, свободный текст), считает доли ответов и собирает сводку по вопросам. Use it for tasks from the "Данные и аналитика" block.
license: MIT
---

# Разбор анкет (survey-parse)

## When to use

- после сбора заявок или опроса есть сырой файл ответов
- нужно посчитать доли «да/нет» и собрать сводку по вопросам
- ответы приходят с разными вариантами записи одного значения

## How to use

```bash
python3 scripts/survey_parse.py --file answers.csv --out normalized.csv
```

```bash
python3 scripts/survey_parse.py --file answers.jsonl --json
```

```bash
python3 scripts/survey_parse.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| чтение CSV (заголовки в первой строке) и JSONL | implemented |
| нормализация булевых ответов в единый вид | implemented |
| сводка по каждому вопросу: число ответов, топ-значений, доля «да» | implemented |
| выгрузка нормализованной таблицы в CSV | implemented |
| отметка пустых и некорректных ответов | implemented |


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

- понимает только простые вопросы: одиночный выбор, да/нет, свободный текст
- не строит кросс-таблицы и не считает статистику по подгруппам
- файл должен быть в UTF-8

Portfolio block: data — Данные и аналитика.
