---
name: ffmpeg-recipe
description: Builds ready-to-run ffmpeg commands for common tasks: scale, crop, concat, audio, thumbnail, watermark, subtitles, web video and GIF. Use it in the "Видео и монтаж" block for the "FFmpeg Recipe — ffmpeg command builder" task on local files.
license: MIT
---

# FFmpeg Recipe — ffmpeg command builder

## When to use

- a task from the "Видео и монтаж" block: ffmpeg recipe — ffmpeg command builder;
- the input is a local file, no network or API keys needed;
- you need a clear report and an exit code, not a black box.

## Usage

```bash
python3 scripts/ffmpeg_recipe.py --task scale --input in.mp4 --output out.mp4 --width 1080
```
```bash
python3 scripts/ffmpeg_recipe.py --task web --input in.mp4 --output out.mp4
```
```bash
python3 scripts/ffmpeg_recipe.py --task subtitles --input in.mp4 --srt subs.srt --output out.mp4
```

```bash
python3 scripts/ffmpeg_recipe.py --demo
```

```bash
python3 scripts/ffmpeg_recipe.py --self-test
```

## What it does

- задачи: scale, crop, concat, audio, thumbnail, watermark, subtitles, web, gif, reels, trim
- экранирование путей и аргументов
- готовый JSON с командой и параметрами
- вывод команды в stdout или запись в файл


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--output` (the caller chooses the path); no other file is created or modified;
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

- Команда только собирается, ffmpeg не запускается.
- Нужно знать параметры исходника: кодек, разрешение, частоту кадров.
- Опции подбираются под типовые случаи, а не под любой исходник.
