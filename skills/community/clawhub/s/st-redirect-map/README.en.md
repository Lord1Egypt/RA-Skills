# Redirect Map — redirect map

Builds and validates a redirect map: finds duplicate sources, loops, long chains, self-redirects and unsupported status codes, and produces .htaccess rules plus a rule table. Use when moving pages or restructuring a site. Works offline.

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

- Проверяет дубли источников и пустые адреса
- Находит циклы и строит цепочки редиректов
- Проверяет код ответа: 301, 302, 307, 308
- Отмечает редирект на самого себя
- Генерирует файл .htaccess с правилами Redirect

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/redirect_map.py --demo
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/redirect_map.py --file redirects.json --base https://example.ru
```
```bash
python3 scripts/redirect_map.py --file redirects.json --out redirects.htaccess
```
```bash
python3 scripts/redirect_map.py --demo
```

## Exit codes

0 — ошибок нет; 2 — в правилах есть ошибки; 1 — ошибка ввода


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
