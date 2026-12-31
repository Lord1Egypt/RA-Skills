# Page Speed Checklist — page speed checklist

Checks a finished HTML page against a speed checklist: HTML size, image and script counts, lazy loading, image alt text, width and height attributes, meta description, viewport, web fonts and inline styles. Produces a table with a verdict per item. Use before publishing a landing page. Works offline.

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

- Проверяет размер HTML и количество ресурсов на странице
- Ищет картинки без loading=lazy, без alt и без width/height
- Проверяет наличие meta description и viewport
- Считает скрипты, CSS-файлы, веб-шрифты и инлайн-стили
- Разделяет критичные замечания и предупреждения, код выхода 2 при критичных

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/page_speed_checklist.py --demo
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/page_speed_checklist.py --file page.html
```
```bash
python3 scripts/page_speed_checklist.py --file page.html --out checklist.md
```
```bash
python3 scripts/page_speed_checklist.py --demo
```

## Exit codes

0 — критичных замечаний нет; 2 — есть критичные замечания; 1 — ошибка ввода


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
