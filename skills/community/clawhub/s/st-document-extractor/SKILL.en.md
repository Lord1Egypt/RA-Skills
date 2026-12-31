---
name: document-extractor
description: "Извлекает текст и структуру из PDF, DOCX, XLSX, PPTX, TXT, MD и HTML (только стандартная библиотека), отдаёт markdown и детерминированную оценку токенов, умеет сравнивать с бюджетом. Нужно засунуть документ в контекст агента и понять, влезет ли он. Keywords: pdf to markdown, docx extract, document parsing, токены, контекст, извлечение текста."
license: MIT
---

# Doc Extract — документы в markdown + оценка токенов

Извлекает текст и структуру из PDF, DOCX, XLSX, PPTX, TXT, MD и HTML (только стандартная библиотека), отдаёт markdown и детерминированную оценку токенов, умеет сравнивать с бюджетом.

## When to apply

Нужно засунуть документ в контекст агента и понять, влезет ли он.

## How to use

```bash
python3 skills/document-extractor/scripts/doc_extract.py --help
python3 skills/document-extractor/scripts/doc_extract.py --demo
```

Алгоритм:

1. Запустить doc_extract.py FILE --tokens.
2. Если оценка выше бюджета — сжать через промпт-компрессор и повторить.
3. Передать markdown агенту.
4. Для PDF без текстового слоя нужен OCR (вне скилла).

## Options and output

- Скрипт работает офлайн: только стандартная библиотека Python 3.12, без сети, ключей и внешних пакетов.
- `--demo` даёт детерминированный пример — его можно показать клиенту и проверить установку.
- Коды возврата: `0` — успех, `2` — неверные аргументы или нет файла, `3` — превышен бюджет (где применимо).

| Формат | Как читается |
|---|---|
| PDF | текстовый слой (OCR не делаем) |
| DOCX | word/document.xml, заголовки и списки |
| XLSX | sharedStrings + worksheets в markdown-таблицу |
| PPTX | ppt/slides/slide*.xml |
| HTML | свой мини-парсер |

Ограничения: сканированные PDF → нужен OCR; оценка токенов — эвристика (латиница ≈4 симв./токен, кириллица ≈2), а не счётчик провайдера.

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
