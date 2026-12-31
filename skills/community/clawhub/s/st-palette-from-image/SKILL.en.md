---
name: palette-from-image
description: Extracts a palette from a PNG file: dominant colors, their shares and text variants, with JSON output. Use it in the "Дизайн и креативы" block for the "Palette From Image — palette extractor" task on local files.
license: MIT
---

# Palette From Image — palette extractor

## When to use

- a task from the "Дизайн и креативы" block: palette from image — palette extractor;
- the input is a local file, no network or API keys needed;
- you need a clear report and an exit code, not a black box.

## Usage

```bash
python3 scripts/palette_from_image.py --input photo.png --colors 6
```
```bash
python3 scripts/palette_from_image.py --input photo.png --colors 4 --json
```
```bash
python3 scripts/palette_from_image.py --input photo.png --colors 6 --out palette.json
```

```bash
python3 scripts/palette_from_image.py --demo
```

```bash
python3 scripts/palette_from_image.py --self-test
```

## What it does

- собственный декодер PNG (чанки IHDR/IDAT, zlib, фильтры) без внешних библиотек
- квантование цветов и выборка характерных оттенков
- доля каждого цвета в кадре
- вывод в JSON и запись в файл


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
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

- Поддерживается только PNG (8 бит, RGB/RGBA, без чересстрочности).
- JPEG и WEBP не читаются.
- Результат зависит от размера картинки, большие файлы лучше уменьшать заранее.
