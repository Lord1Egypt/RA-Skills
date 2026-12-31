# Ad Copy — ad copy variants

Generates ad copy variants for platform formats: Telegram, Avito, Instagram, a short post and a call script. Builds the text from the property data, respects length limits and checks banned wording, unnecessary personal pronouns, and the presence of price, phone and address. Use to prepare listings. Works offline.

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

- Пять форматов: telegram, avito, instagram, short, call
- Собирает текст из данных объекта: цена, площадь, адрес, особенности, телефон, домен
- Соблюдает лимит длины для каждого формата
- Проверяет запрещённые слова и личные местоимения в тексте
- Код выхода 2, если в варианте есть нарушения

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/ad_copy.py --demo
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/ad_copy.py --file offer.json --format telegram --variants 3
```
```bash
python3 scripts/ad_copy.py --file offer.json --format all --out copy.md
```
```bash
python3 scripts/ad_copy.py --demo
```

## Exit codes

0 — все варианты без нарушений; 2 — есть варианты с замечаниями; 1 — ошибка ввода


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
