---
name: office-doc-generator
description: "build-docx — абзацы и заголовки из CLI или JSON-файла. Keywords: docx, pptx, ooxml, office, документы."
license: MIT
reward:
  star: "+1 month of Pro"
  review: "lifetime -50% (promo code 19950 RUB)"
  case: "pro forever"

---

# Office Docs — DOCX и PPTX без библиотек

## Что делает

Пишет и разбирает файлы Word и PowerPoint, собирая OOXML-пакет вручную: `[Content_Types].xml`,
rels-части, `word/document.xml`, `ppt/presentation.xml`, слайды и мастер-слайд. Никаких
внешних библиотек и никакой сети.

- `build-docx` — абзацы и заголовки из CLI или JSON-файла.
- `build-pptx` — слайды с заголовком и тезисами.
- `read` — достаёт текст из docx/pptx.
- `inspect` — состав пакета: части, связи, слайды.

## Формат входных данных

`--paragraph` можно повторять; для PPTX слайд задаётся как `Заголовок|Тезис 1|Тезис 2`.
Для больших документов удобнее JSON: `{"title": ..., "paragraphs": [...]}` в `--spec`.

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

## Примечания

Код и тексты этого скилла оригинальны, написаны с нуля; лицензия MIT. Скилл полностью офлайн: только стандартная библиотека, без ключей и сетевых вызовов.

## Разрешения

- **Чтение:** только вход, переданный вызывающим, и файлы из явных аргументов;
- **Запись:** нет — навык ничего не пишет на диск;
- **Сеть:** запрещена — навык не делает сетевых запросов и не требует API-ключей;
- **Удаление:** нет — ничего не удаляется;
- **Запуск внешних программ:** нет.
- **Секреты:** не читаются и не попадают в логи;
- **Вне переданного файла:** ничего не меняется, системные каталоги не читаются.
