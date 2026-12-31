---
name: markdown-toc
description: Строит оглавление для Markdown-файла или папки документов: заголовки, якоря, уровни вложенности, вставка между маркерами. Use it for tasks from the "Операционка" block.
license: MIT
---

# Оглавление Markdown (markdown-toc)

## When to use

- у документа появились разделы и нужен кликабельный оглавление
- надо собрать оглавление по папке с документацией
- нужно проверить, что якоря совпадают с заголовками

## How to use

```bash
python3 scripts/markdown_toc.py --file doc.md --insert
```

```bash
python3 scripts/markdown_toc.py --dir docs/ --out toc.md
```

```bash
python3 scripts/markdown_toc.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| сбор заголовков и генерация ссылок-якорей | implemented |
| вставка оглавления между маркерами <!-- toc -->/<!-- /toc --> или в начало файла | implemented |
| построение оглавления по папке с относительными ссылками | implemented |
| проверка существующих якорей и битых ссылок внутри документа | implemented |


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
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

- файлы читаются в UTF-8, markdown-разметка не рендерится
- поддерживаются только заголовки # и обычный текст
- кодовые блоки не исключаются из разбора

Portfolio block: ops — Операционка.
