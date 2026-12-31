# API Client Gen — API client generator

Generates a Python client from an OpenAPI 3 spec: collects operations and parameters, prints the endpoint list, and writes a module with a urllib-based client class or a full package with __init__.py, client.py and example.py. Use to avoid hand-writing clients. Works offline.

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

- Читает OpenAPI 3 в JSON и собирает операции с параметрами
- Переводит имена операций в snake_case для имён методов
- Печатает список эндпоинтов без генерации кода
- Создаёт модуль или пакет с клиентом на urllib.request
- Код генерируется без внешних зависимостей

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/api_client_gen.py --demo
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/api_client_gen.py --spec openapi.json --list
```
```bash
python3 scripts/api_client_gen.py --spec openapi.json --out client.py --class-name ApiClient
```
```bash
python3 scripts/api_client_gen.py --spec openapi.json --package api_client
```

## Exit codes

0 — успех; 2 — в спецификации нет операций; 1 — ошибка ввода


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
