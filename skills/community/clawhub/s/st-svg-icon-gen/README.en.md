# SVG Icon Gen — SVG icon generator

Generates simple SVG icons: circle, square, triangle, star, arrow, diamond, line and bolt, with fill, stroke, radius and background.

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

- 8 базовых фигур
- размер иконки, viewBox, заливка, обводка и её толщина
- скругление углов и необязательный фон
- проверка результата парсером XML
- вывод в stdout или запись в файл

## Install

```bash
npm install -g @szhmi/svg-icon-gen-spru
svg-icon-gen-spru --help
```

See [INSTALL.md](INSTALL.md) for details.

## Usage

```bash
python3 scripts/svg_icon_gen.py --shape circle --size 64 --out icon.svg
```
```bash
python3 scripts/svg_icon_gen.py --shape arrow --fill '#f5c518' --stroke '#111111'
```
```bash
python3 scripts/svg_icon_gen.py --list-shapes
```

Runs fully offline, Python 3.12 standard library only, no API keys, no network.

## Contents

- `SKILL.md` — skill description and use cases;
- `SKILL.en.md` — English version;
- `scripts/svg_icon_gen.py` — working script;
- `examples/demo.md` — example input and output;
- `server.json` — MCP manifest.

## Exit codes

0 — success; 1 — input error; 2 — problems found.


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT, see `LICENSE`.
