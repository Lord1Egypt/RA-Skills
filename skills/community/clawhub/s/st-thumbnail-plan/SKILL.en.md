---
name: thumbnail-plan
description: Builds a cover and shot plan for a vertical reel: three cover options with headline, subline and rationale, 1080x1920 canvas and safe-area requirements, and a shot table with timing. Checks text length, overlapping shots, a hook in the first shot and a call to action in the last one. Use before rendering. Works offline.
license: MIT
---

# Thumbnail Plan — cover and shot plan

## When to use

- подготовить обложку перед рендером;
- проверить тайминг кадров ролика;
- убедиться, что есть хук и призыв;

## Usage

```bash
python3 scripts/thumbnail_plan.py --file reel.json
```
```bash
python3 scripts/thumbnail_plan.py --file reel.json --out plan.md
```
```bash
python3 scripts/thumbnail_plan.py --demo
```

## What it does

- Три варианта обложки: цена или площадь, название объекта, заголовок ролика
- Требования к холсту 1080x1920, 30 fps и безопасным зонам
- Таблица кадров с таймингом и текстом
- Проверки: длина текста, пересечение кадров, выход за длительность
- Проверяет наличие хука в первом кадре и призыва в последнем


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

0 — план без замечаний; 2 — есть замечания к плану; 1 — ошибка ввода

## Limitations

- Только стандартная библиотека Python 3.12
- Работает офлайн, без сети и API-ключей
- План текстовый: картинки обложки скрипт не рисует
