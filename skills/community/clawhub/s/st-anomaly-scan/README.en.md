# Сканер аномалий — anomaly-scan

S.T. skill from the "Данные и аналитика" block (data).

Ищет аномалии в CSV: выбросы в числовых колонках, редкие значения, пропуски, дубликаты строк и несогласованные форматы.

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

- поиск выбросов по межквартильному размаху и по среднему/стандартному отклонению
- подсчёт пропусков и уникальных значений по колонкам
- поиск дубликатов строк
- поиск смешанных форматов дат и чисел в одной колонке
- выгрузка подозрительных строк в отдельный CSV

## Install

```bash
cp -r anomaly-scan ~/.agents/skills/
python3 anomaly-scan/scripts/anomaly_scan.py --self-test
```

## Examples

```bash
python3 scripts/anomaly_scan.py --file data.csv --out suspicious.csv
python3 scripts/anomaly_scan.py --file data.csv --json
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
