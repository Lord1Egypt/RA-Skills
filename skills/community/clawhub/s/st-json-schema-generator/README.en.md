# Генератор JSON Schema — json-schema-generator

S.T. skill from the "Разработка" block (dev).

Строит JSON Schema из примера JSON или из шапки CSV и проверяет данные по этой схеме, подсвечивая несовпадения типов и обязательность полей.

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

- вывод схемы из примера JSON с угадыванием типов и вложенности
- вывод схемы по колонкам CSV
- проверка JSON-файла по схеме: типы, обязательные поля, лишние поля
- генерация Python-словаря и TypeScript-типа из схемы

## Install

```bash
cp -r json-schema-generator ~/.agents/skills/
python3 json-schema-generator/scripts/json_schema_gen.py --self-test
```

## Examples

```bash
python3 scripts/json_schema_gen.py --input example.json --out schema.json
python3 scripts/json_schema_gen.py --input example.json --validate payload.json
```


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT
