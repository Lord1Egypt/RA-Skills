# Редактор тона — tone-of-voice-editor

S.T. skill from the "Контент и текст" block (content).

Проверяет и правит тон текста: убирает канцелярит, штампы и эвфемизмы, подсвечивает пассивные формулировки и слишком сложные предложения.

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

- поиск канцеляризмов и штампов с подсказкой замены
- поиск эвфемизмов и размытых формулировок
- деление текста на предложения и оценка длины
- поиск пассивных конструкций («было сделано»)
- автоматическая замена по словарю замен
- итоговый отчёт: сколько правок, доля разговорных слов, средняя длина предложения

## Install

```bash
cp -r tone-of-voice-editor ~/.agents/skills/
python3 tone-of-voice-editor/scripts/tone_editor.py --self-test
```

## Examples

```bash
python3 scripts/tone_editor.py --text post.md --rules rules.json --out fixed.md
python3 scripts/tone_editor.py --text post.md --json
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
