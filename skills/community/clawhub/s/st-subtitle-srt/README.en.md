# Subtitle SRT — subtitle fixer

Checks and fixes SRT subtitles: finds overlaps, gaps, long and fast cues, shifts timings, splits long text and converts to WebVTT.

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

- разбор SRT: номера, таймкоды, текст реплики
- проверка: пустые реплики, перекрытия, паузы, длина текста и скорость чтения
- сдвиг таймкодов на любое число секунд
- разбивка длинных реплик по словам с ограничением по длительности
- конвертация в WebVTT и выгрузка в файл

## Install

```bash
npm install -g @szhmi/subtitle-srt-spru
subtitle-srt-spru --help
```

See [INSTALL.md](INSTALL.md) for details.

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

Runs fully offline, Python 3.12 standard library only, no API keys, no network.

## Contents

- `SKILL.md` — skill description and use cases;
- `SKILL.en.md` — English version;
- `scripts/subtitle_srt.py` — working script;
- `examples/demo.md` — example input and output;
- `server.json` — MCP manifest.

## Exit codes

0 — success; 1 — input error; 2 — problems found.


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT, see `LICENSE`.
