# Budget Check — budget vs actual

Compares planned vs actual budget from CSV: per-category variance, totals, overspend and underspend, Markdown report.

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

- `-h, --help            show this help message and exit`
- `--input INPUT, -i INPUT`
- `--tolerance TOLERANCE, -t TOLERANCE`
- `--json`
- `--out OUT             файл для отчёта`
- `--demo`
- `--self-test`

## Install

```bash
npm install -g @szhmi/budget-check-spru
budget-check-spru --help
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/budget_check.py --input budget.csv --tolerance 5
```
```bash
python3 scripts/budget_check.py --input budget.csv --json --out report.json
```
```bash
python3 scripts/budget_check.py --demo
```

Runs fully offline, Python 3.12 standard library only, no API keys, no network.

## Contents

- `SKILL.md` — skill description and use cases;
- `SKILL.en.md` — English version;
- `scripts/budget_check.py` — working script;
- `examples/demo.md` — input/output example;
- `server.json` — MCP manifest.


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT, see [LICENSE](LICENSE).
