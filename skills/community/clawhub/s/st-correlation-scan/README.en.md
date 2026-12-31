# Correlation Scan — CSV correlations

Finds related numeric columns in a CSV: detects numeric columns, computes the Pearson coefficient for every pair, ranks pairs by strength and drops weak ones by threshold. Prints a link table and writes a report. Use to spot dependencies in a data export. Works offline.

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

- Определяет числовые колонки и отбрасывает текстовые
- Считает коэффициент Пирсона для каждой пары числовых колонок
- Ранжирует пары по модулю корреляции
- Применяет порог сильной связи и минимальное число строк
- Выводит Markdown-таблицу или JSON

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/correlation_scan.py --demo
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/correlation_scan.py --file data.csv --threshold 0.6
```
```bash
python3 scripts/correlation_scan.py --file data.csv --columns price area --out corr.md
```
```bash
python3 scripts/correlation_scan.py --demo
```

## Exit codes

0 — успех; 2 — в файле нет пар числовых колонок; 1 — ошибка ввода


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT. See `LICENSE`.
