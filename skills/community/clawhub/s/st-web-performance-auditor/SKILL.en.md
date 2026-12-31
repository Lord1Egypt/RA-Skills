---
name: web-performance-auditor
description: Checks a finished HTML page against a speed checklist: HTML size, image and script counts, lazy loading, image alt text, width and height attributes, meta description, viewport, web fonts and inline styles. Produces a table with a verdict per item. Use before publishing a landing page. Works offline.
license: MIT
---

# Page Speed Checklist — page speed checklist

## When to use

- проверить лендинг перед публикацией;
- найти тяжёлые картинки и лишние скрипты;
- получить чек-лист правок;

## Usage

```bash
python3 scripts/page_speed_checklist.py --file page.html
```
```bash
python3 scripts/page_speed_checklist.py --file page.html --out checklist.md
```
```bash
python3 scripts/page_speed_checklist.py --demo
```

## What it does

- Проверяет размер HTML и количество ресурсов на странице
- Ищет картинки без loading=lazy, без alt и без width/height
- Проверяет наличие meta description и viewport
- Считает скрипты, CSS-файлы, веб-шрифты и инлайн-стили
- Разделяет критичные замечания и предупреждения, код выхода 2 при критичных


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

0 — критичных замечаний нет; 2 — есть критичные замечания; 1 — ошибка ввода

## Limitations

- Только стандартная библиотека Python 3.12
- Работает офлайн, без сети и API-ключей
- Проверяет разметку, а не реальные замеры скорости в браузере
