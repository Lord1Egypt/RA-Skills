# cncverdict — CNC/laser sign + shape toolpaths to GRBL G-code for AI agents

![cncverdict demo](examples/demo.png)

Text or shapes in, checked G-code and preview out — before the board is ruined. One tiny pure-Rust binary (475 KB, zero crates,
no downloads, works offline): JSON spec in, picture + JSON verdict out.
Built for AI agents first — CLI, MCP server and agent skill included —
and equally usable by a human in a terminal.

Vectric VCarve Pro is a 700 MB, $699 desktop app (checked 2026-12-16). This covers the simple sign/shape job in one tiny binary an agent can drive; it is not a general CAD/CAM suite (that is CAD-For-AI's lane).

## Quick start

```bash
cargo build --release          # binary: target/release/cncverdict
./target/release/cncverdict demo --out job.gcode
./target/release/cncverdict make spec.json --out job.gcode
cncverdict demo --out job.gcode --preview preview.png
```

Exit code 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is a single JSON verdict; warnings and failures are always explicit.

## Worked example (S4-style: spec -> verdict)

Demo: "NAZMUL WORKSHOP" sign, 600x150x12 mm board, 3.175 mm bit, 2 mm deep. Result: **2947 mm toolpath, 2 passes, ~9.2 min, 264 G-code lines**, verdict PASS.

The full demo spec is `examples/demo.json`; the picture above is its output.
Every number in the verdict traces back to that spec — change an input and
the verdict changes with it. Nothing is looked up online and no data is
invented to fill gaps.

## What it does

- Single-line stroke font for engraving text, with letter size/spacing control
- Rectangle, frame, circle, star and drill-hole patterns; profile paths offset by bit radius so cut size matches asked size
- Depth split into passes from your depth-per-pass; GRBL G-code with safe start (units, absolute, spindle, safe Z) and home at end
- Safety verdict: FAIL if any move leaves board/machine area or depth exceeds material thickness
- Preview PNG plus path length, pass count and time estimate (path/feed + rapids + plunges)

## Honest limits

Generates and checks files only; it never drives a machine. Air-cut first (run with no material) and check work zero. Feed/speed for your material and bit are your responsibility — the tool only flags absurd values.

## MCP server

```bash
cargo build --release   # MCP spawns the compiled binary
node mcp-server.mjs     # stdio, tool: make_cnc_job (path or specJson)
```

## Agent skill

`skill/cncverdict/SKILL.md` — drop into Claude Code / Cursor / any agent
that reads skills. It states the agent rules, including never inventing
inputs and never softening a FAIL.

## Tests

Demo run 3x byte-identical (stdout + picture). Edge cases covered:
depth>thickness FAIL; text too wide FAIL; feed 0 -> error; 100x50 rect offset path = 308mm; gcode has units/spindle-off/air-cut note. Bad input exits 2 with a clear
message; a FAIL verdict exits 1.

Siblings: domverdict, flowverdict, floorverdict, mapverdict, fontverdict
and the nine other 2026-12-17 verdict tools.
MIT (c) Md Nazmul Haque (Naz Neural Labs)
