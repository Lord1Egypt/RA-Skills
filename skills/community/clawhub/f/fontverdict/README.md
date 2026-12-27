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
