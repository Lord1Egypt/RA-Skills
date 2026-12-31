# Когорты (лайт) — cohort-lite

S.T. skill from the "Данные и аналитика" block (data).

Считает когорты по дате регистрации и удержание по периодам: таблица «месяц когорты × период» с долями активных.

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

- определение когорты по месяцу регистрации
- расчёт удержания по периодам (день/неделя/месяц на выбор)
- таблица в Markdown и в CSV
- средние и итоговые доли по строкам и столбцам

## Install

```bash
cp -r cohort-lite ~/.agents/skills/
python3 cohort-lite/scripts/cohort_lite.py --self-test
```

## Examples

```bash
python3 scripts/cohort_lite.py --file users.csv --registration reg_date --activity activity_date
python3 scripts/cohort_lite.py --file users.csv --registration reg_date --activity activity_date --out cohort.csv
```


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT
