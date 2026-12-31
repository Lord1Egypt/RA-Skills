---
name: pricing-page-copywriter
description: Готовит варианты текстов о стоимости под канал (пост, лендинг, скрипт, КП) с оговорками, якорем цены и призывом к действию. Use it for tasks from the "Лиды и продажи" block.
license: MIT
---

# Тексты о цене (pricing-page-copywriter)

## When to use

- нужно объяснить цену клиенту или на лендинге
- цена выглядит непонятно и отпугивает
- нужно несколько версий одного текста под разные каналы

## How to use

```bash
python3 scripts/pricing_copy.py --price 189000 --unit 'за м²' --out price.md
```

```bash
python3 scripts/pricing_copy.py --price 189000 --unit 'за м²' --json
```

```bash
python3 scripts/pricing_copy.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| генерация вариантов под каналы: пост, лендинг, скрипт, КП | implemented |
| структура: ценность, якорь, включено в цену, оговорка, CTA | implemented |
| проверка длины под лимиты канала | implemented |
| подстановка цены и пересчёт цены за единицу | implemented |
| выгрузка всех вариантов в Markdown или JSON | implemented |


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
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

- тексты — шаблоны, их нужно адаптировать под продукт
- не строит финансовую модель и не проверяет рынок
- числа берутся из переданных аргументов

Portfolio block: lead — Лиды и продажи.
