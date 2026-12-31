# Data Dictionary — CSV data dictionary

Builds a data dictionary for a CSV: column types, range and average, missing values, uniqueness and most frequent values.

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

- определение типа колонки: int, float, money, date, bool, text
- минимум, максимум, среднее по числовым колонкам
- доля и количество пропусков, число уникальных значений
- частые значения и список пустых колонок
- вывод в JSON и запись в файл

## Install

```bash
npm install -g @szhmi/data-dictionary-spru
data-dictionary-spru --help
```

See [INSTALL.md](INSTALL.md) for details.

## Usage

```bash
python3 scripts/data_dictionary.py --input data.csv
```
```bash
python3 scripts/data_dictionary.py --input data.csv --json
```
```bash
python3 scripts/data_dictionary.py --input data.csv --out dict.json
```

Runs fully offline, Python 3.12 standard library only, no API keys, no network.

## Contents

- `SKILL.md` — skill description and use cases;
- `SKILL.en.md` — English version;
- `scripts/data_dictionary.py` — working script;
- `examples/demo.md` — example input and output;
- `server.json` — MCP manifest.

## Exit codes

0 — success; 1 — input error; 2 — problems found.


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT, see `LICENSE`.
