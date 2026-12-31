# Маскировка персональных данных — pii-redactor

S.T. skill from the "Разработка" block (dev).

Находит и маскирует персональные данные в тексте и выгрузках: телефоны, e-mail, паспортные данные, карты, СНИЛС, ИНН и адреса.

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

- детект телефонов, e-mail, паспорта РФ, карт, СНИЛС, ИНН, адресов и имён-в-паспорте
- маскирование с сохранением формата (первые и последние цифры)
- разные режимы: mask, detect, hash (замена на хэш)
- JSON-вывод списка найденных совпадений
- замена в файлах и вывод в stdout

## Install

```bash
cp -r pii-redactor ~/.agents/skills/
python3 pii-redactor/scripts/pii_redactor.py --self-test
```

## Examples

```bash
python3 scripts/pii_redactor.py --file text.md --mode mask --out clean.md
python3 scripts/pii_redactor.py --file text.md --mode detect --json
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
