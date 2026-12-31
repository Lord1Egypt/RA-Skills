# Формулы в XLSX — xlsx-formulas

S.T. skill from the "Документы и отчёты" block (docs).

Создаёт XLSX-файл с таблицей, итоговыми строками и формулами без внешних библиотек и проверяет, что формулы в книге считаются логически.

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

- запись .xlsx средствами стандартной библиотеки (zipfile + XML)
- лист с данными из CSV
- формулы SUM, AVERAGE, MIN, MAX, IF
- выгрузка списка формул книги для проверки
- разбор формул и проверка ссылок на диапазоны

## Install

```bash
cp -r xlsx-formulas ~/.agents/skills/
python3 xlsx-formulas/scripts/xlsx_formulas.py --self-test
```

## Examples

```bash
python3 scripts/xlsx_formulas.py --input data.csv --out book.xlsx
python3 scripts/xlsx_formulas.py --input data.csv --out book.xlsx --check
```


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT
