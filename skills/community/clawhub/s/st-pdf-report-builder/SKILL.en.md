---
name: pdf-report-builder
description: "Верстает PDF-отчёт из Markdown, CSV или JSON: A4, встроенный шрифт с кириллицей, заголовки, списки, таблицы, многостраничная вёрстка. Только стандартная библиотека. Нужен PDF для клиента или в мессенджер без офисных пакетов. Keywords: pdf report, markdown to pdf, отчёт pdf, вёрстка pdf."
license: MIT
---

# PDF Report — отчёт в PDF из Markdown/CSV/JSON

Верстает PDF-отчёт из Markdown, CSV или JSON: A4, встроенный шрифт с кириллицей, заголовки, списки, таблицы, многостраничная вёрстка. Только стандартная библиотека.

## When to apply

Нужен PDF для клиента или в мессенджер без офисных пакетов.

## How to use

```bash
python3 skills/pdf-report-builder/scripts/extract.py --help
python3 skills/pdf-report-builder/scripts/extract.py --demo
```

Алгоритм:

1. Подготовить Markdown (или --data CSV/JSON).
2. Запустить extract.py --md file.md --out report.pdf.
3. Проверить результат извлечением текста.
4. Приложить PDF к лиду.

## Options and output

- Скрипт работает офлайн: только стандартная библиотека Python 3.12, без сети, ключей и внешних пакетов.
- `--demo` даёт детерминированный пример — его можно показать клиенту и проверить установку.
- Коды возврата: `0` — успех, `2` — неверные аргументы или нет файла, `3` — превышен бюджет (где применимо).

Входы: Markdown (#, списки, таблицы, абзацы), CSV (строки таблицей), JSON (плоский массив).

Ограничения: только базовые элементы — без картинок, колонтитулов и оглавления.

## Common mistakes

- Запустили без `--demo` на несуществующем файле — будет код `2`, так и задумано.
- Windows: команда `python3` может называться `python`.
- JSON печатается в stdout, его удобно перенаправлять в файл.

## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.
