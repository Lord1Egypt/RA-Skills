# Log Parser — log file analyzer

Parses a text log: ERROR/WARN/INFO levels, frequent messages, hourly and daily timeline, filters by level and text.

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

- извлечение времени и уровня из строки лога
- подсчёт строк по уровням, отдельно считаются ERROR и FATAL
- частые сообщения с нормализацией чисел и id
- таймлайн по часам или по дням
- фильтры: по уровню, по подстроке, только ошибки

## Install

```bash
npm install -g @szhmi/log-parser-spru
log-parser-spru --help
```

See [INSTALL.md](INSTALL.md) for details.

## Usage

```bash
python3 scripts/log_parser.py --file app.log
```
```bash
python3 scripts/log_parser.py --file app.log --errors-only --top 10
```
```bash
python3 scripts/log_parser.py --file app.log --timeline day --json
```

Runs fully offline, Python 3.12 standard library only, no API keys, no network.

## Contents

- `SKILL.md` — skill description and use cases;
- `SKILL.en.md` — English version;
- `scripts/log_parser.py` — working script;
- `examples/demo.md` — example input and output;
- `server.json` — MCP manifest.

## Exit codes

0 — success; 1 — input error; 2 — problems found.


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT, see `LICENSE`.
