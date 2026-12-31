---
name: citation-fact-checker
description: Checks a text for unsupported claims: numbers without units, absolute wording, facts that do not match a local source. Returns a list of findings with type and fragment. Use before publishing a text, post or commercial proposal. Works offline.
license: MIT
---

# Fact Check Lite — fact checking

## When to use

- проверить текст перед публикацией;
- сверить числа в тексте с источником;
- найти абсолютные формулировки;

## Usage

```bash
python3 scripts/fact_check_lite.py --text article.txt --sources source.txt
```
```bash
python3 scripts/fact_check_lite.py --text article.txt --out report.md
```
```bash
python3 scripts/fact_check_lite.py --demo
```

## What it does

- Извлекает факты с числами и единицами измерения, распознаёт сокращения млн, тыс, %
- Ищет абсолютные формулировки: «гарантированно», «лучший», «самый», «100 %»
- Сравнивает значения фактов с числами из локального файла-источника
- Помечает числа без единицы и ссылки без указания источника
- Выводит отчёт в Markdown или JSON, код выхода 2 при найденных замечаниях


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

0 — замечаний нет; 2 — найдены замечания; 1 — ошибка ввода

## Limitations

- Только стандартная библиотека Python 3.12
- Работает офлайн, без сети и API-ключей
- Сверка источников — только с локальными файлами
