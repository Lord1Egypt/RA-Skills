---
name: tone-of-voice-editor
description: Проверяет и правит тон текста: убирает канцелярит, штампы и эвфемизмы, подсвечивает пассивные формулировки и слишком сложные предложения. Use it for tasks from the "Контент и текст" block.
license: MIT
---

# Редактор тона (tone-of-voice-editor)

## When to use

- черновик поста или письма написан слишком официально и не цепляет
- нужно привести текст к дружескому прямому тону бренда
- проверка текста перед публикацией: слишком длинные предложения, пассивный залог, штампы

## How to use

```bash
python3 scripts/tone_editor.py --text post.md --rules rules.json --out fixed.md
```

```bash
python3 scripts/tone_editor.py --text post.md --json
```

```bash
python3 scripts/tone_editor.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| поиск канцеляризмов и штампов с подсказкой замены | implemented |
| поиск эвфемизмов и размытых формулировок | implemented |
| деление текста на предложения и оценка длины | implemented |
| поиск пассивных конструкций («было сделано») | implemented |
| автоматическая замена по словарю замен | implemented |
| итоговый отчёт: сколько правок, доля разговорных слов, средняя длина предложения | implemented |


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

- работает по словарю правил, а не по смыслу текста
- замены задаются в файле правил, дефолтный список — универсальный
- не проверяет факты и орфографию

Portfolio block: content — Контент и текст.

## Mode “text-humanizer”

Раньше это был отдельный навык, теперь — режим навыка «tone-of-voice-editor».

Что делает: Чистит текст от примет машинного текста (RU/EN): пустые вводные, канцелярит, эмодзи, мёртвые лейблы, ровные абзацы. Отчёт: что и почему изменено, токены до/после. Keywords: text humanizer, чистка текста, редактура, текст для людей.

Запуск: `python3 scripts/tone_editor.py --demo` (файл лежит в этом же навыке).
