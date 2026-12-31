# Pivot Lite — pivot table from CSV

Builds a pivot table from CSV: rows, columns, sum/count/avg/min/max aggregation, totals and top-N rows.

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

- агрегации: sum, count, avg, min, max
- строки и столбцы задаются любыми колонками CSV
- итоги по строкам, по столбцам и общий итог
- top-N строк по итогу
- вывод в JSON

## Install

```bash
npm install -g @szhmi/pivot-lite-spru
pivot-lite-spru --help
```

See [INSTALL.md](INSTALL.md) for details.

## Usage

```bash
python3 scripts/pivot_lite.py --input data.csv --rows region --values revenue --agg sum
```
```bash
python3 scripts/pivot_lite.py --input data.csv --rows region --cols quarter --values revenue --top 5
```
```bash
python3 scripts/pivot_lite.py --input data.csv --rows region --values revenue --json
```

Runs fully offline, Python 3.12 standard library only, no API keys, no network.

## Contents

- `SKILL.md` — skill description and use cases;
- `SKILL.en.md` — English version;
- `scripts/pivot_lite.py` — working script;
- `examples/demo.md` — example input and output;
- `server.json` — MCP manifest.

## Exit codes

0 — success; 1 — input error; 2 — problems found.


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** none — the skill writes nothing to disk;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT, see `LICENSE`.
