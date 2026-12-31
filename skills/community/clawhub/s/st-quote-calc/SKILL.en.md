---
name: quote-calc
description: Calculates a commercial offer from a price list: finds the price of each line, multiplies by quantity, applies a percentage discount, adds VAT and builds a Markdown proposal. The order can be a JSON file or text like 'code: quantity'. Use for quick quote calculations. Works offline.
license: MIT
---

# Quote Calc — quote from price list

## When to use

- посчитать КП по прайсу за минуту;
- применить скидку и НДС к заказу;
- собрать предложение по списку позиций;

## Usage

```bash
python3 scripts/quote_calc.py --price-list price.json --items items.json
```
```bash
python3 scripts/quote_calc.py --price-list price.json --items items.json --discount 10 --vat 20
```
```bash
python3 scripts/quote_calc.py --demo
```

## What it does

- Читает прайс и заказ из JSON, заказ принимается и текстом «код: количество»
- Считает суммы по позициям, общую сумму, скидку в процентах и НДС
- Отмечает позиции, которых нет в прайсе, и не добавляет их в итог
- Печатает таблицу позиций и сохраняет Markdown-предложение
- Код выхода 2, если часть позиций не найдена в прайсе


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

0 — успех; 2 — есть позиции без цены; 1 — ошибка ввода

## Limitations

- Только стандартная библиотека Python 3.12
- Работает офлайн, без сети и API-ключей
- Одна ставка НДС на весь расчёт, валюта не конвертируется
