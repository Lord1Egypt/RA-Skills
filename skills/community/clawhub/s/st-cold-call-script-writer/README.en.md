# Скрипт холодного звонка — cold-call-script-writer

S.T. skill from the "Лиды и продажи" block (lead).

Генерирует скрипт холодного звонка под сегмент: структура разговора, вопросы, ветки от возражений и follow-up-касания.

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

- структура звонка: приветствие, выявление потребности, предложение, договорённость
- ветки ответов на типовые возражения по сегменту
- вопросы-квалификаторы
- тайминг этапов разговора
- шаблоны follow-up: письмо, сообщение, звонок через N дней

## Install

```bash
cp -r cold-call-script-writer ~/.agents/skills/
python3 cold-call-script-writer/scripts/cold_call_script.py --self-test
```

## Examples

```bash
python3 scripts/cold_call_script.py --segment b2b --out script.md
python3 scripts/cold_call_script.py --segment b2c --json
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
