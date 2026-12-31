---
name: subtitle-srt
description: Checks and fixes SRT subtitles: finds overlaps, gaps, long and fast cues, shifts timings, splits long text and converts to WebVTT. Use it in the "Видео и монтаж" block for the "Subtitle SRT — subtitle fixer" task on local files.
license: MIT
---

# Subtitle SRT — subtitle fixer

## When to use

- a task from the "Видео и монтаж" block: subtitle srt — subtitle fixer;
- the input is a local file, no network or API keys needed;
- you need a clear report and an exit code, not a black box.

## Usage

```bash
python3 scripts/subtitle_srt.py --file subs.srt --check
```
```bash
python3 scripts/subtitle_srt.py --file subs.srt --shift 1.5 --out fixed.srt
```
```bash
python3 scripts/subtitle_srt.py --file subs.srt --to-vtt --out subs.vtt
```

```bash
python3 scripts/subtitle_srt.py --demo
```

```bash
python3 scripts/subtitle_srt.py --self-test
```

## What it does

- разбор SRT: номера, таймкоды, текст реплики
- проверка: пустые реплики, перекрытия, паузы, длина текста и скорость чтения
- сдвиг таймкодов на любое число секунд
- разбивка длинных реплик по словам с ограничением по длительности
- конвертация в WebVTT и выгрузка в файл


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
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

- Разбивка идёт по словам, без переноса по смыслу.
- Скорость чтения считается в символах в секунду.
- Другие форматы субтитров не поддерживаются.
