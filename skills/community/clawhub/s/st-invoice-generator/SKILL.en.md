---
name: invoice-generator
description: Формирует счёт и КП по позициям: нумерация строк, суммы, НДС, итог, реквизиты — в Markdown, HTML и JSON. Use it for tasks from the "Документы и отчёты" block.
license: MIT
---

# Генератор счёта (invoice-generator)

## When to use

- нужен счёт или коммерческое предложение по списку услуг
- позиции приходят из таблицы или CSV
- надо проверить арифметику итогов до отправки

## How to use

```bash
python3 scripts/invoice_gen.py --input items.json --out invoice.md
```

```bash
python3 scripts/invoice_gen.py --input items.json --html invoice.html --json invoice.json
```

```bash
python3 scripts/invoice_gen.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| счёт из JSON-позиций: количество, цена, скидка, НДС | implemented |
| проверка арифметики по каждой строке и по итогу | implemented |
| экспорт в Markdown, HTML и JSON | implemented |
| нумерация позиций и итоговые строки | implemented |
| шаблон реквизитов клиента и исполнителя | implemented |


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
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

- расчёты только в рублях, без валют
- НДС считается одной ставкой на весь документ
- не печатает PDF и не подписывает документ

Portfolio block: docs — Документы и отчёты.
