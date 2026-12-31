# Lead Score — lead prioritisation

Scores and ranks leads by transparent rules: budget mentioned, concrete interest in a property, contact details, completeness of the request, recency and source. Computes a score, gives a level (hot, warm, cold) and shows why points were given. Use to start with the most important leads. Works offline.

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

- Шесть правил начисления с весами: бюджет, объект, контакт, полнота, свежесть, источник
- Определяет уровень лида: горячий от 70, тёплый от 40
- Ранжирует лидов по убыванию балла
- Показывает разбор: за какое правило сколько баллов начислено
- Код выхода 2, если есть горячие лиды, которыми надо заняться

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/lead_score.py --demo
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/lead_score.py --leads leads.json
```
```bash
python3 scripts/lead_score.py --leads leads.json --out priority.md
```
```bash
python3 scripts/lead_score.py --demo
```

## Exit codes

0 — успех; 2 — есть горячие лиды; 1 — ошибка ввода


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
