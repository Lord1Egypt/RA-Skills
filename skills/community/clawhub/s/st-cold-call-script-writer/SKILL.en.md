---
name: cold-call-script-writer
description: Генерирует скрипт холодного звонка под сегмент: структура разговора, вопросы, ветки от возражений и follow-up-касания. Use it for tasks from the "Лиды и продажи" block.
license: MIT
---

# Скрипт холодного звонка (cold-call-script-writer)

## When to use

- нужен скрипт для обзвона базы
- звонящий теряется на возражении «дорого» или «не интересно»
- нужен план follow-up после первого касания

## How to use

```bash
python3 scripts/cold_call_script.py --segment b2b --out script.md
```

```bash
python3 scripts/cold_call_script.py --segment b2c --json
```

```bash
python3 scripts/cold_call_script.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| структура звонка: приветствие, выявление потребности, предложение, договорённость | implemented |
| ветки ответов на типовые возражения по сегменту | implemented |
| вопросы-квалификаторы | implemented |
| тайминг этапов разговора | implemented |
| шаблоны follow-up: письмо, сообщение, звонок через N дней | implemented |


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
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

- шаблоны общие, их нужно переписать под продукт и голос
- не считает конверсию и не подбирает объект по базе
- тексты на русском, без англоязычных версий

Portfolio block: lead — Лиды и продажи.
