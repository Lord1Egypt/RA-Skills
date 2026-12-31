# Secrets Scan — secret detection

Searches files for exposed keys, tokens, passwords and connection strings: private keys, cloud keys, JWTs, passwords in code, connection strings, generic secrets. Shows masked matches with severity. Use before committing or publishing. Works offline.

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

- Девять типов правил: приватные ключи, ключи облаков, токены, JWT, пароли, строки подключения
- Показывает совпадения в замаскированном виде, секрет не печатается целиком
- Присваивает уровень критичности каждой находке
- Пропускает служебные папки и бинарные файлы
- Пишет JSON-отчёт и возвращает код выхода 2 при критичных находках

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/secrets_scan.py --demo
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/secrets_scan.py --dir ./src
```
```bash
python3 scripts/secrets_scan.py --dir . --ext .env .py --json
```
```bash
python3 scripts/secrets_scan.py --demo
```

## Exit codes

0 — критичных находок нет; 2 — найдены критичные находки; 1 — ошибка ввода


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
