# Quote Calc — quote from price list

Calculates a commercial offer from a price list: finds the price of each line, multiplies by quantity, applies a percentage discount, adds VAT and builds a Markdown proposal. The order can be a JSON file or text like 'code: quantity'. Use for quick quote calculations. Works offline.

## Free, forever

The Free tier is open to everyone, forever — no key, no card. A star and a review are
not a paywall, they are a bonus on top:

| Action | What you get | How it is verified |
|---|---|---|
| ⭐ GitHub star | +1 month of Pro (all skills and recipes) | automatically, in 2 seconds |
| 📝 Catalogue review or a case post | Lifetime at 50 % off — a 9 950 ₽ promo code | manually: link or screenshot |
| 🐛 Case study or bug report | Pro forever | manually: an issue or a public case |

Claim a bonus: https://st-skills.ru/reward/
Repository: https://github.com/Stason1985/st-skills

## Features

- Читает прайс и заказ из JSON, заказ принимается и текстом «код: количество»
- Считает суммы по позициям, общую сумму, скидку в процентах и НДС
- Отмечает позиции, которых нет в прайсе, и не добавляет их в итог
- Печатает таблицу позиций и сохраняет Markdown-предложение
- Код выхода 2, если часть позиций не найдена в прайсе

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/quote_calc.py --demo
```

See `INSTALL.md` for details.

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

## Exit codes

0 — успех; 2 — есть позиции без цены; 1 — ошибка ввода


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT. See `LICENSE`.
