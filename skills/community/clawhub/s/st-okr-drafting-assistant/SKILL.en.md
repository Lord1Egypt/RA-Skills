---
name: okr-drafting-assistant
description: Собирает черновик OKR из целей и ключевых результатов, оценивает измеримость формулировок, считает средний уровень уверенности и делает сводку. Use it for tasks from the "Операционка" block.
license: MIT
---

# Черновик OKR (okr-drafting-assistant)

## When to use

- нужно сформулировать OKR на квартал
- формулировки результатов размыты — «улучшить работу»
- нужна сводка по нескольким целям и их уверенности

## How to use

```bash
python3 scripts/okr_draft.py --input okr.json --out okr.md
```

```bash
python3 scripts/okr_draft.py --input okr.json --json
```

```bash
python3 scripts/okr_draft.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| структура: цель, ключевые результаты, метрика, значение, уверенность | implemented |
| проверка измеримости: есть ли метрика, число, срок | implemented |
| поиск размытых глаголов без числа | implemented |
| средний уровень уверенности по цели и по периоду | implemented |
| экспорт в Markdown и JSON | implemented |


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

- оценка уверенности — по заданной шкале, не по факту выполнения
- не проверяет достижимость целей и их связь между собой
- метрики не сверяются с системой аналитики

Portfolio block: ops — Операционка.
