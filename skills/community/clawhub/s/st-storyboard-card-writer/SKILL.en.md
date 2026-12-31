---
name: storyboard-card-writer
description: Разбирает сценарий на карточки раскадровки: тайминг, текст на экране, тип кадра, длительность и общий хронометраж ролика. Use it for tasks from the "Видео и виал" block.
license: MIT
---

# Карточки раскадровки (storyboard-card-writer)

## When to use

- есть сценарий ролика, нужно разложить его по кадрам
- нужно проверить, что хронометраж укладывается в формат
- нужен список карточек для монтажа

## How to use

```bash
python3 scripts/storyboard_cards.py --script scenario.md --out cards.md
```

```bash
python3 scripts/storyboard_cards.py --script scenario.md --limit 30 --json
```

```bash
python3 scripts/storyboard_cards.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| разбор сценария на блоки по маркерам или абзацам | implemented |
| автоматический тайминг по числу слов | implemented |
| типы кадров: текст, интерьер, 3D-бокс, CTA | implemented |
| общий хронометраж и проверка лимита длины | implemented |
| выгрузка в Markdown и JSON | implemented |


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | success |
| 1 | bad input or missing file |
| 2 | problems found |

## Limits

- текст кадра не пишется — только берётся из сценария
- тип кадра задаётся вручную в сценарии или по умолчанию
- по монтажной сетке не строит таймлайн

Portfolio block: video — Видео и виал.
