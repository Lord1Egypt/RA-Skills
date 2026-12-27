# patternverdict — sewing pattern drafting from measurements for AI agents

![patternverdict demo](examples/demo.png)

Measurements in, printable pattern pieces and fabric length out. One tiny pure-Rust binary (488 KB, zero crates,
no downloads, works offline): JSON spec in, picture + JSON verdict out.
Built for AI agents first — CLI, MCP server and agent skill included —
and equally usable by a human in a terminal.

CLO 3D asks for 16 GB RAM and 10 GB free SSD; Gerber AccuMark 3D 16 GB RAM and 60 GB free (vendor pages, Dec 2026). This is the agent-drivable first step, not a 3D garment simulator.

## Quick start

```bash
cargo build --release          # binary: target/release/patternverdict
./target/release/patternverdict demo --out pattern.png
./target/release/patternverdict draft spec.json --out pattern.png
patternverdict draft spec.json --out pattern.png --svg pattern.svg --pdf pages.pdf
```

Exit code 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is a single JSON verdict; warnings and failures are always explicit.

## Worked example (S4-style: spec -> verdict)

Demo: shirt, chest 96 cm, ease 8 cm, seam 1.5 cm, 114 cm fabric. Result: front/back 28x74 cm, sleeves x2, **fabric 1.37 m**, grading S-XL, verdict PASS. Add `--svg pattern.svg --pdf pages.pdf` for true-scale print files.

The full demo spec is `examples/demo.json`; the picture above is its output.
Every number in the verdict traces back to that spec — change an input and
the verdict changes with it. Nothing is looked up online and no data is
invented to fill gaps.

## What it does

- Shirt (front/back/sleeve), dress (bodice+skirt) and pants blocks from standard drafting proportions
- Ease and seam allowance added separately; grain line and cut count on every piece
- True-scale SVG (mm) and tiled A4/Letter PDF with page numbers and a 10x10 cm test square on page 1
- Size grading table (XS-XXL, 4 cm chest steps around your size = M)
- Fabric nesting estimate across your fabric width, with layout PNG

## Honest limits

A starting block, not a fit guarantee: body-shape differences no formula captures. Sew a muslin/toile in cheap fabric before cutting good cloth, and measure the PDF test square (must be exactly 10 cm) before trusting print scale.

## MCP server

```bash
cargo build --release   # MCP spawns the compiled binary
node mcp-server.mjs     # stdio, tool: draft_pattern (path or specJson)
```

## Agent skill

`skill/patternverdict/SKILL.md` — drop into Claude Code / Cursor / any agent
that reads skills. It states the agent rules, including never inventing
inputs and never softening a FAIL.

## Tests

Demo run 3x byte-identical (stdout + picture). Edge cases covered:
missing chest -> error naming field; dress draft; pants draft; zero seam -> warning. Bad input exits 2 with a clear
message; a FAIL verdict exits 1.

Siblings: domverdict, flowverdict, floorverdict, mapverdict, fontverdict
and the nine other 2026-12-17 verdict tools.
MIT (c) Md Nazmul Haque (Naz Neural Labs)
