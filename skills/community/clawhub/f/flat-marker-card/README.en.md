# flat-marker-card

**English** | [简体中文](README.md)

Reproduces a "flat-color acrylic / marker greeting-card" art style using AI image generation plus deterministic Python post-processing, and ships two companion deliverables:

1. **Color artwork (成品_填色.jpg)** — a 1:1 flat-color illustration (5–7 colors, no black outlines, no shading) with a **numbered acrylic paint swatch strip** appended below. The 1→N badge on each chip is the painting order — acrylic is opaque and covers underlying layers, so the order matters.
2. **Line art (成品_线稿.jpg)** — a pencil line drawing of the same composition with an **exact 3×3 grid** overlaid, so a beginner can sketch the proportions before painting.

A default Christmas master image (wind sprite + XMAS) is bundled. If the user names neither subject nor background, it is used as-is with zero image-generation calls. If they name one, only that part is replaced ("point and swap").

## Preview

| Color artwork with swatch strip | Line art with 3×3 grid |
|---|---|
| ![color](docs/成品_填色.jpg) | ![line](docs/成品_线稿.jpg) |

Left: square artwork + numbered acrylic swatch strip (1→7 = painting order). Right: the pencil style reference (`assets/style_ref_line.jpg`) with the exact red 3×3 grid. Delivered line art is redrawn by the image model from the color artwork, then gridded with the same `grid` command.

## Install

```bash
# Any SKILL.md-capable agent (Claude Code / Codex / Cursor / OpenCode / Gemini CLI / OpenClaw / Hermes / ...)
npx skills add BreadKid/flat-marker-card
```

Or copy this directory into your agent's skills folder (see the table below).

## Supported agents

| Agent | Image generation | View image | Install location |
|---|---|---|---|
| Claude Code | via MCP (OpenRouter / image-gen-mcp etc.) | `Read` | `~/.claude/skills/` |
| Codex CLI | via MCP `generate_image` | `Read` | `~/.codex/skills/` |
| Cursor | via MCP | `Read` | `.cursor/skills/` or `~/.cursor/skills/` |
| Gemini CLI | nanobanana extension `/edit` | `read_file` / `@path` | `~/.gemini/skills/` |
| OpenCode | built-in `generate_image` | `read` | `~/.config/opencode/skills/` |
| OpenClaw | built-in `image_generate` (needs `mediaModels.image` + a provider key) | `view_image` | `~/.openclaw/workspace/skills/` or `~/.openclaw/skills/` |
| Hermes Agent | `tool_search` to load an image MCP | `vision_analyze` | `~/.hermes/skills/` |
| WorkBuddy | `ImageGen` | `ViewImage` | `~/.workbuddy/skills/` |

Exact tool names and parameters are in `references/agents.md`.

## Requirements

- `python3` + `Pillow` (`pip install pillow`)
- An image-generation tool that accepts **multiple reference images** (any row above; Claude Code / Codex / Cursor ship without one and need an MCP), each reference under 5MB
- A CJK font on the system for the swatch labels (macOS / Windows have one; on Linux install `Noto Sans CJK` or WenQuanYi)

## Workflow (SKILL.md has the full version)

```
reference → prep (shrink to <4.5MB) → image model: color draft → check text / shading / color count
          → decorate (script adds 4-point stars, dots) → color_final_square.png
          → prep → image model: line art → grid (exact 3×3 + hollow star outlines)
          → swatches (append numbered strip) → final color artwork
```

Grids, stars and swatch strips are all drawn by `scripts/postprocess.py`; the model only handles the character art. That keeps the grid straight and stops the model from adding shadows.

## Script subcommands

```bash
python3 scripts/postprocess.py prep      --input <img> [--out-dir <dir>]        # JPG <4.5MB + 1200px preview
python3 scripts/postprocess.py decorate  --input <img> --output <img> --stars "nx,ny,r,rot;..." --star-color "#D89F2C|sample@nx,ny" [--dots ...]
python3 scripts/postprocess.py grid      --input <line> --output <img> --grid-n 3 [--stars ...] [--preview <jpg>]
python3 scripts/postprocess.py swatches  --input <square> --output <img> --swatches "Red:#C8292E;Green:#227944;..." [--note "..."] [--lang zh|en] [--preview <jpg>]
```

Coordinates are 0–1000 normalized. The order you list `--swatches` in is the painting order.

**Language**: the skill is bilingual. When you interact entirely in English the agent switches the swatch strip to English — `--lang en` for the title and default note, English `--swatches` names, and an English `--note`. Mixed Chinese/English input keeps Chinese. English notes are longer, so the script wraps them and grows the band by a line; the artwork stays square.

**Output size control**: `decorate` / `grid` / `swatches` all accept `--max-px` (long-edge cap, default 1600) and `--max-kb`. For `.jpg` output `--max-kb` is a hard budget (quality steps down to q40); for `.png` it only warns — the paper texture and 1–2px grid lines in this style do not survive palette quantization, and a PNG shrunk below ~1200px is useless as a tracing guide. A 1600px JPG is roughly 250KB vs ~1.2MB for PNG; both print fine at A4.

## Notes

- The swatch strip is bilingual: pass `--lang en` (the agent does this automatically when you write in English) plus English `--swatches` names and `--note`. The prompts in `references/prompts.md` are already English; the SKILL.md body is Chinese.
- ClawHub publishes everything under MIT-0. This repo is MIT; see `LICENSE`.

## License

MIT
