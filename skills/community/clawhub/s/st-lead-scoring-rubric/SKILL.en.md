---
name: lead-scoring-rubric
description: Scores and ranks leads by transparent rules: budget mentioned, concrete interest in a property, contact details, completeness of the request, recency and source. Computes a score, gives a level (hot, warm, cold) and shows why points were given. Use to start with the most important leads. Works offline.
license: MIT
---

# Lead Score — lead prioritisation

## When to use

- понять, кого звать первым;
- отсортировать входящие заявки;
- объяснить, почему лид получил такой балл;

## Usage

```bash
python3 scripts/lead_score.py --leads leads.json
```
```bash
python3 scripts/lead_score.py --leads leads.json --out priority.md
```
```bash
python3 scripts/lead_score.py --demo
```

## What it does

- Шесть правил начисления с весами: бюджет, объект, контакт, полнота, свежесть, источник
- Определяет уровень лида: горячий от 70, тёплый от 40
- Ранжирует лидов по убыванию балла
- Показывает разбор: за какое правило сколько баллов начислено
- Код выхода 2, если есть горячие лиды, которыми надо заняться


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

0 — успех; 2 — есть горячие лиды; 1 — ошибка ввода

## Limitations

- Только стандартная библиотека Python 3.12
- Работает офлайн, без сети и API-ключей
- Свежесть считается по полю created в формате ISO 8601

## Mode “lead-qualifier”

Раньше это был отдельный навык, теперь — режим навыка «lead-scoring-rubric».

Что делает: Считает скоринг лида по бюджету, сроку и потребности, раскладывает по приоритету, даёт причины и шаблоны первого ответа. Телефоны выводятся только маской. Keywords: lead scoring, qualification, заявки, скоринг, лиды, воронка. Keywords: lead…

Запуск: `python3 scripts/lead_score.py --demo` (файл лежит в этом же навыке).
