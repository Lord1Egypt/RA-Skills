---
name: ad-copy-generator
description: Generates ad copy variants for platform formats: Telegram, Avito, Instagram, a short post and a call script. Builds the text from the property data, respects length limits and checks banned wording, unnecessary personal pronouns, and the presence of price, phone and address. Use to prepare listings. Works offline.
license: MIT
---

# Ad Copy — ad copy variants

## When to use

- написать объявление под конкретную площадку;
- получить несколько вариантов текста;
- проверить текст на запрещённые формулировки;

## Usage

```bash
python3 scripts/ad_copy.py --file offer.json --format telegram --variants 3
```
```bash
python3 scripts/ad_copy.py --file offer.json --format all --out copy.md
```
```bash
python3 scripts/ad_copy.py --demo
```

## What it does

- Пять форматов: telegram, avito, instagram, short, call
- Собирает текст из данных объекта: цена, площадь, адрес, особенности, телефон, домен
- Соблюдает лимит длины для каждого формата
- Проверяет запрещённые слова и личные местоимения в тексте
- Код выхода 2, если в варианте есть нарушения


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

0 — все варианты без нарушений; 2 — есть варианты с замечаниями; 1 — ошибка ввода

## Limitations

- Только стандартная библиотека Python 3.12
- Работает офлайн, без сети и API-ключей
- Шаблоны текстовые, без генерации новых формулировок языковой моделью
