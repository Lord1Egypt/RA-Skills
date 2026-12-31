# Metric Defs — metric dictionary

Parses a CSV table and proposes a metric dictionary: detects each column type (dates, money, percentages, numbers, flags, identifiers, text), counts missing, unique, min, max and average values, and suggests a metric name, aggregation and formula. Use before building reports. Works offline.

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

- Классифицирует колонки: даты, деньги, проценты, числа, флаги, идентификаторы, текст
- Считает пропуски, уникальные значения, минимум, максимум и среднее
- Предлагает имя метрики, агрегацию (сумма, среднее, максимум) и формулу
- Отмечает колонки, где тип данных стоит проверить
- Выводит Markdown-словарь или JSON

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/metric_defs.py --demo
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/metric_defs.py --file data.csv
```
```bash
python3 scripts/metric_defs.py --file data.csv --out metrics.md
```
```bash
python3 scripts/metric_defs.py --demo
```

## Exit codes

0 — успех; 2 — в файле нет колонок; 1 — ошибка ввода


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
