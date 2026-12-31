---
name: style-guide
description: Собирает гайд по стилю бренда из правил в JSON/YAML-подобном виде и проверяет тексты на соответствие этому гайду. Use it for tasks from the "Контент и текст" block.
license: MIT
---

# Гайд по стилю (style-guide)

## When to use

- нужно зафиксировать правила письма бренда в одном файле
- проверка готового текста: запрещённые слова, длина абзаца, цифры вместо слов
- передача правил подрядчику или копирайтеру

## How to use

```bash
python3 scripts/style_guide.py --build rules.json --out style-guide.md
```

```bash
python3 scripts/style_guide.py --check text.md --rules rules.json
```

```bash
python3 scripts/style_guide.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| генерация style-guide.md по файлу правил | implemented |
| проверка текста: стоп-слова, стоп-паттерны, длина абзаца и предложения | implemented |
| проверка написания чисел: 100 или сто — по правилу | implemented |
| отчёт с указанием мест нарушений | implemented |
| режимы --check и --build | implemented |


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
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

- правила читаются из простого JSON-файла, YAML не поддерживается
- проверки — регулярки и словари, без понимания контекста
- не проверяет орфографию

Portfolio block: content — Контент и текст.
