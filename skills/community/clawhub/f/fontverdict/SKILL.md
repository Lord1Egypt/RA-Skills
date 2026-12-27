---
name: fontverdict
description: Generate a real TrueType font from parametric glyphs with a weight parameter, plus an SVG specimen sheet. Pure Rust binary, zero crates. Use when a user wants a custom font, logo lettering font, or font files generated headlessly.
---

# fontverdict

```bash
cargo build --release
./target/release/fontverdict --name MyFont --weight 90 --out MyFont.ttf --specimen specimen.svg
```

Weight 20 (thin) to 220 (black). Glyphs A-Z a-z 0-9 punctuation.
Honest limit: angular style, no kerning/hinting/ligatures yet.

## Details

# fontverdict — tiny font engine for AI agents

fontverdict is a tiny font engine in pure Rust with zero crates: one
445 KB binary generates a real TrueType font (.ttf, 7.5 KB, 70 glyphs)
from parametric stroke glyphs, with a weight parameter from thin to
black, plus an SVG specimen sheet. FontForge and Glyphs are heavy GUI
apps an agent cannot drive; fontverdict is declarative and headless.

## Quick start

```bash
cargo build --release
./target/release/fontverdict --name MyFont --weight 90 --out MyFont.ttf --specimen specimen.svg
./target/release/fontverdict --name MyFont --weight 160 --out MyFont-Bold.ttf
```

Glyphs: A-Z, a-z, 0-9, basic punctuation, space. The TTF is written
from scratch (cmap, glyf, loca, hmtx, name, OS/2, checksums) and
verified in Chrome via @font-face and parsed by fontTools.

## Honest limits

Angular techno style, not a professional typeface. No kerning,
hinting, ligatures or non-Latin scripts yet.

## Agent skill

`skill/fontverdict/SKILL.md` for Claude Code / Cursor / any agent.

Siblings: domverdict, flowverdict, floorverdict, mapverdict.
MIT © Md Nazmul Haque (Naz Neural Labs)


## Workflow for agents

1. Ask for font name and weight (20 thin to 220 black) if not given.
2. Build once with cargo build --release, then run the binary with --name, --weight, --out and --specimen.
3. Verify the .ttf exists and is non-empty, and show the SVG specimen to the user.
4. State the honest limits: angular glyph style, no kerning, hinting or ligatures yet. It is a display/logo font generator, not a text-face replacement.
