# Карточки раскадровки — storyboard-card-writer

S.T. skill from the "Видео и виал" block (video).

Разбирает сценарий на карточки раскадровки: тайминг, текст на экране, тип кадра, длительность и общий хронометраж ролика.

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

- разбор сценария на блоки по маркерам или абзацам
- автоматический тайминг по числу слов
- типы кадров: текст, интерьер, 3D-бокс, CTA
- общий хронометраж и проверка лимита длины
- выгрузка в Markdown и JSON

## Install

```bash
cp -r storyboard-card-writer ~/.agents/skills/
python3 storyboard-card-writer/scripts/storyboard_cards.py --self-test
```

## Examples

```bash
python3 scripts/storyboard_cards.py --script scenario.md --out cards.md
python3 scripts/storyboard_cards.py --script scenario.md --limit 30 --json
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
