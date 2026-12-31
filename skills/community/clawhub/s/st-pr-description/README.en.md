# Описание проекта — pr-description

S.T. skill from the "Разработка" block (dev).

Собирает описание проекта по шаблону: назначение, ключевые возможности, установка, использование, ограничения — и проверяет готовность к публикации.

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

- генерация Markdown-описания из JSON-данных
- проверка структуры: обязательные разделы на месте
- проверка длины описания и числа пунктов
- режим --scan по папке проекта: список файлов и команд
- финальный отчёт о готовности

## Install

```bash
cp -r pr-description ~/.agents/skills/
python3 pr-description/scripts/pr_description.py --self-test
```

## Examples

```bash
python3 scripts/pr_description.py --input meta.json --out DESCRIPTION.md
python3 scripts/pr_description.py --scan ./project --check DESCRIPTION.md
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
