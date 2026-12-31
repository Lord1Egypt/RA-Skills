# Sitemap Gen — sitemap builder

Builds sitemap.xml from a folder of HTML pages: reads title and meta description, sets priority and change frequency by path depth, and writes valid XML. Checks empty titles, duplicate URLs and broken internal links. Use before publishing a site. Works offline.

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

- Обходит папку рекурсивно и собирает все .html-страницы
- Читает <title> и meta description каждой страницы
- Проставляет <changefreq> и <priority> по глубине пути
- Ищет дубли URL, пустые title и отсутствие description
- Проверяет внутренние ссылки на несуществующие файлы

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/sitemap_gen.py --demo
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/sitemap_gen.py --root ./site --base https://example.ru --out sitemap.xml
```
```bash
python3 scripts/sitemap_gen.py --root ./site --base https://example.ru --json
```
```bash
python3 scripts/sitemap_gen.py --demo
```

## Exit codes

0 — проверки пройдены; 2 — найдены замечания; 1 — ошибка ввода


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT. See `LICENSE`.
