---
name: office-doc-generator
description: "Creates and reads DOCX/PPTX straight from OOXML with the standard library only. Keywords: docx, pptx, ooxml, office, документы, презентация."
license: MIT
---

# Office Docs — DOCX and PPTX without libraries

## What it does

Writes and parses Word and PowerPoint files by assembling the OOXML package by hand:
`[Content_Types].xml`, rels parts, `word/document.xml`, `ppt/presentation.xml`, slides and a
slide master. No third-party libraries and no network.

- `build-docx` — paragraphs and headings from the CLI or a JSON file.
- `build-pptx` — slides with a title and bullet points.
- `read` — extracts text from docx/pptx.
- `inspect` — shows the package layout: parts, relationships, slides.

Slides are given as `Title|Bullet 1|Bullet 2`; larger documents are easier to pass as JSON
through `--spec`.

## Запуск

```bash
python3 skills/office-doc-generator/scripts/office_docs.py build-docx --title "Отчёт" --paragraph "Первая строка" --out report.docx
python3 skills/office-doc-generator/scripts/office_docs.py build-pptx --title "Презентация" --slide "Заголовок|Тезис" --out deck.pptx
python3 skills/office-doc-generator/scripts/office_docs.py read report.docx
python3 skills/office-doc-generator/scripts/office_docs.py inspect deck.pptx
python3 skills/office-doc-generator/scripts/office_docs.py --demo
```

## Демо

Собирает DOCX с 9 абзацами и PPTX с 2 слайдами, читает их обратно и показывает проверку связей.

## Notes

The code and the texts of this skill are original and written from scratch; the licence is MIT. The skill works fully offline: standard library only, no API keys, no network calls.

## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** none — the skill writes nothing to disk;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.
