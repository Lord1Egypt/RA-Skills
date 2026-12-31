# FFmpeg Recipe — ffmpeg command builder

Builds ready-to-run ffmpeg commands for common tasks: scale, crop, concat, audio, thumbnail, watermark, subtitles, web video and GIF.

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

- задачи: scale, crop, concat, audio, thumbnail, watermark, subtitles, web, gif, reels, trim
- экранирование путей и аргументов
- готовый JSON с командой и параметрами
- вывод команды в stdout или запись в файл

## Install

```bash
npm install -g @szhmi/ffmpeg-recipe-spru
ffmpeg-recipe-spru --help
```

See [INSTALL.md](INSTALL.md) for details.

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

Runs fully offline, Python 3.12 standard library only, no API keys, no network.

## Contents

- `SKILL.md` — skill description and use cases;
- `SKILL.en.md` — English version;
- `scripts/ffmpeg_recipe.py` — working script;
- `examples/demo.md` — example input and output;
- `server.json` — MCP manifest.

## Exit codes

0 — success; 1 — input error; 2 — problems found.


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--output` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT, see `LICENSE`.
