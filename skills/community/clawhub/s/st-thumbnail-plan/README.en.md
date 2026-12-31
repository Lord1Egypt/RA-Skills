# Thumbnail Plan — cover and shot plan

Builds a cover and shot plan for a vertical reel: three cover options with headline, subline and rationale, 1080x1920 canvas and safe-area requirements, and a shot table with timing. Checks text length, overlapping shots, a hook in the first shot and a call to action in the last one. Use before rendering. Works offline.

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

- Три варианта обложки: цена или площадь, название объекта, заголовок ролика
- Требования к холсту 1080x1920, 30 fps и безопасным зонам
- Таблица кадров с таймингом и текстом
- Проверки: длина текста, пересечение кадров, выход за длительность
- Проверяет наличие хука в первом кадре и призыва в последнем

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/thumbnail_plan.py --demo
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/thumbnail_plan.py --file reel.json
```
```bash
python3 scripts/thumbnail_plan.py --file reel.json --out plan.md
```
```bash
python3 scripts/thumbnail_plan.py --demo
```

## Exit codes

0 — план без замечаний; 2 — есть замечания к плану; 1 — ошибка ввода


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
