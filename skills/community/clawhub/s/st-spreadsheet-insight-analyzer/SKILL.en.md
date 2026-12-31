---
name: spreadsheet-insight-analyzer
description: "Читает CSV и XLSX (zip+xml, без openpyxl), нормализует значения, считает сводку по колонкам, находит дубли и выбросы по IQR, пишет report.md, report.json и normalized.csv. Пришла выгрузка лидов, цен или объявлений и надо быстро её понять. Keywords: csv analysis, xlsx analysis, data cleaning, excel, таблица, выгрузка."
license: MIT
---

# Spreadsheet Insights — анализ CSV/XLSX без pandas

Читает CSV и XLSX (zip+xml, без openpyxl), нормализует значения, считает сводку по колонкам, находит дубли и выбросы по IQR, пишет report.md, report.json и normalized.csv.

## When to apply

Пришла выгрузка лидов, цен или объявлений и надо быстро её понять.

## How to use

```bash
python3 skills/spreadsheet-insight-analyzer/scripts/spreadsheet-insight-analyzer.py --help
python3 skills/spreadsheet-insight-analyzer/scripts/spreadsheet-insight-analyzer.py --demo
```

Алгоритм:

1. Запустить analyze.py FILE --out ./report.
2. Открыть report.md: сводка и аномалии.
3. Взять normalized.csv как чистую базу.
4. Проверить дубли и выбросы вручную.

## Options and output

- Скрипт работает офлайн: только стандартная библиотека Python 3.12, без сети, ключей и внешних пакетов.
- `--demo` даёт детерминированный пример — его можно показать клиенту и проверить установку.
- Коды возврата: `0` — успех, `2` — неверные аргументы или нет файла, `3` — превышен бюджет (где применимо).

Отчёт: report.md — человекочитаемая сводка, report.json — для автоматизации, normalized.csv — очищенная таблица.

Ограничения: формулы XLSX не считаются; «подозрительные» значения помечаются эвристикой.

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
