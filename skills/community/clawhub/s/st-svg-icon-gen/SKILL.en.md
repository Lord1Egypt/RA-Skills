---
name: svg-icon-gen
description: Generates simple SVG icons: circle, square, triangle, star, arrow, diamond, line and bolt, with fill, stroke, radius and background. Use it in the "Дизайн и креативы" block for the "SVG Icon Gen — SVG icon generator" task on local files.
license: MIT
---

# SVG Icon Gen — SVG icon generator

## When to use

- a task from the "Дизайн и креативы" block: svg icon gen — svg icon generator;
- the input is a local file, no network or API keys needed;
- you need a clear report and an exit code, not a black box.

## Usage

```bash
python3 scripts/svg_icon_gen.py --shape circle --size 64 --out icon.svg
```
```bash
python3 scripts/svg_icon_gen.py --shape arrow --fill '#f5c518' --stroke '#111111'
```
```bash
python3 scripts/svg_icon_gen.py --list-shapes
```

```bash
python3 scripts/svg_icon_gen.py --demo
```

```bash
python3 scripts/svg_icon_gen.py --self-test
```

## What it does

- 8 базовых фигур
- размер иконки, viewBox, заливка, обводка и её толщина
- скругление углов и необязательный фон
- проверка результата парсером XML
- вывод в stdout или запись в файл


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

- `0` — success, output produced;
- `1` — input error (missing file, wrong arguments);
- `2` — problems found in the data or input (depends on the skill).

## Limitations

- Только простые геометрические фигуры, без путей и текста.
- Цвета задаются строками и не проверяются.
- Иконка не оптимизируется для веба.
