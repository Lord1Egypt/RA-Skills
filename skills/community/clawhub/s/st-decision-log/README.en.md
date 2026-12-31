# Decision Log — decision log

Keeps a JSONL decision log: context, options, decision, owner and date; shows history per key and finds conflicting entries.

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
- `--log LOG, -l LOG     файл журнала`
- `--key KEY, -k KEY     ключ решения`
- `--context CONTEXT     контекст`
- `--option OPTION       вариант (можно повторять)`
- `--decision DECISION, -d DECISION`
- `--owner OWNER, -o OWNER`
- `--date DATE           дата в формате ГГГГ-ММ-ДД`
- `--list                показать все записи`
- `--json`
- `--demo`
- `--self-test`

## Install

```bash
npm install -g @szhmi/decision-log-spru
decision-log-spru --help
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/decision_log.py --log decisions.jsonl --key pricing
```
```bash
python3 scripts/decision_log.py --log decisions.jsonl --list --json
```
```bash
python3 scripts/decision_log.py --demo
```

Runs fully offline, Python 3.12 standard library only, no API keys, no network.

## Contents

- `SKILL.md` — skill description and use cases;
- `SKILL.en.md` — English version;
- `scripts/decision_log.py` — working script;
- `examples/demo.md` — input/output example;
- `server.json` — MCP manifest.


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** none — the skill writes nothing to disk;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT, see [LICENSE](LICENSE).
