# Гайд по стилю — style-guide

S.T. skill from the "Контент и текст" block (content).

Собирает гайд по стилю бренда из правил в JSON/YAML-подобном виде и проверяет тексты на соответствие этому гайду.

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

- генерация style-guide.md по файлу правил
- проверка текста: стоп-слова, стоп-паттерны, длина абзаца и предложения
- проверка написания чисел: 100 или сто — по правилу
- отчёт с указанием мест нарушений
- режимы --check и --build

## Install

```bash
cp -r style-guide ~/.agents/skills/
python3 style-guide/scripts/style_guide.py --self-test
```

## Examples

```bash
python3 scripts/style_guide.py --build rules.json --out style-guide.md
python3 scripts/style_guide.py --check text.md --rules rules.json
```


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT
