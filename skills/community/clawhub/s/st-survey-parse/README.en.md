# Разбор анкет — survey-parse

S.T. skill from the "Данные и аналитика" block (data).

Разбирает анкеты из CSV или JSONL: нормализует ответы (да/нет, 1/0, свободный текст), считает доли ответов и собирает сводку по вопросам.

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

- чтение CSV (заголовки в первой строке) и JSONL
- нормализация булевых ответов в единый вид
- сводка по каждому вопросу: число ответов, топ-значений, доля «да»
- выгрузка нормализованной таблицы в CSV
- отметка пустых и некорректных ответов

## Install

```bash
cp -r survey-parse ~/.agents/skills/
python3 survey-parse/scripts/survey_parse.py --self-test
```

## Examples

```bash
python3 scripts/survey_parse.py --file answers.csv --out normalized.csv
python3 scripts/survey_parse.py --file answers.jsonl --json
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
