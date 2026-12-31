---
name: pr-description
description: Собирает описание проекта по шаблону: назначение, ключевые возможности, установка, использование, ограничения — и проверяет готовность к публикации. Use it for tasks from the "Разработка" block.
license: MIT
---

# Описание проекта (pr-description)

## When to use

- нужно написать описание своего проекта или пакета
- проверка описания перед публикацией: есть все разделы, нет лишних слов
- генерация разделов из структуры проекта (файлы и команды)

## How to use

```bash
python3 scripts/pr_description.py --input meta.json --out DESCRIPTION.md
```

```bash
python3 scripts/pr_description.py --scan ./project --check DESCRIPTION.md
```

```bash
python3 scripts/pr_description.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| генерация Markdown-описания из JSON-данных | implemented |
| проверка структуры: обязательные разделы на месте | implemented |
| проверка длины описания и числа пунктов | implemented |
| режим --scan по папке проекта: список файлов и команд | implemented |
| финальный отчёт о готовности | implemented |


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

- описание собирается из данных, которые вы передали, а не анализирует код проекта
- назначение придумывает шаблон, содержание — из ваших данных
- проверка структуры не оценивает качество формулировок

Portfolio block: dev — Разработка.
