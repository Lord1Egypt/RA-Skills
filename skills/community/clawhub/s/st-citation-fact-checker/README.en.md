# Fact Check Lite — fact checking

Checks a text for unsupported claims: numbers without units, absolute wording, facts that do not match a local source. Returns a list of findings with type and fragment. Use before publishing a text, post or commercial proposal. Works offline.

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

- Извлекает факты с числами и единицами измерения, распознаёт сокращения млн, тыс, %
- Ищет абсолютные формулировки: «гарантированно», «лучший», «самый», «100 %»
- Сравнивает значения фактов с числами из локального файла-источника
- Помечает числа без единицы и ссылки без указания источника
- Выводит отчёт в Markdown или JSON, код выхода 2 при найденных замечаниях

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/fact_check_lite.py --demo
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/fact_check_lite.py --text article.txt --sources source.txt
```
```bash
python3 scripts/fact_check_lite.py --text article.txt --out report.md
```
```bash
python3 scripts/fact_check_lite.py --demo
```

## Exit codes

0 — замечаний нет; 2 — найдены замечания; 1 — ошибка ввода


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT. See `LICENSE`.
