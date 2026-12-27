# timberverdict — furniture cut list + board packing for AI agents

![timberverdict demo](examples/demo.png)

Table, bed or bookshelf dimensions in, cut list and board layout out. One tiny pure-Rust binary (469 KB, zero crates,
no downloads, works offline): JSON spec in, picture + JSON verdict out.
Built for AI agents first — CLI, MCP server and agent skill included —
and equally usable by a human in a terminal.

SketchUp Pro wants 6 GB disk / 8 GB RAM (Trimble, checked 2026-12-16). Cabinet-specific agent tools exist (e.g. dowelcraft); this is general furniture — table, bed, bookshelf — with board packing and waste.

## Quick start

```bash
cargo build --release          # binary: target/release/timberverdict
./target/release/timberverdict demo --out layout.png
./target/release/timberverdict plan spec.json --out layout.png
```

Exit code 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is a single JSON verdict; warnings and failures are always explicit.

## Worked example (S4-style: spec -> verdict)

Demo: 1500x900x750 mm table from 2400x300x25 mm boards. Result: **4 boards, waste 31%, est cost 7800 BDT**, verdict WARN (leg stock-thickness warning included — legs need 75 mm stock or lamination).

The full demo spec is `examples/demo.json`; the picture above is its output.
Every number in the verdict traces back to that spec — change an input and
the verdict changes with it. Nothing is looked up online and no data is
invented to fill gaps.

## What it does

- Table, bed frame and bookshelf piece lists (name, length, width, thickness, quantity) from overall dimensions
- Shelf packing of pieces onto your board size with kerf; boards needed and waste %
- Board layout PNG with every piece labelled; cut list beside it
- Warnings: piece larger than board (FAIL), stock thinner than piece needs, shelf-sag and slender-leg rules of thumb, tall-shelf tip-over
- Cost from your board/hardware prices; screw estimate (4 per piece)

## Honest limits

No load guarantee. Span/sag warnings are stated rules of thumb, not engineering. Wood species, joint strength and moisture movement are not modelled. Check joints with an experienced carpenter for heavy use; wear safety gear when cutting.

## MCP server

```bash
cargo build --release   # MCP spawns the compiled binary
node mcp-server.mjs     # stdio, tool: plan_furniture (path or specJson)
```

## Agent skill

`skill/timberverdict/SKILL.md` — drop into Claude Code / Cursor / any agent
that reads skills. It states the agent rules, including never inventing
inputs and never softening a FAIL.

## Tests

Demo run 3x byte-identical (stdout + picture). Edge cases covered:
top longer than board FAIL; long thin shelf sag warning; bed plan. Bad input exits 2 with a clear
message; a FAIL verdict exits 1.

Siblings: domverdict, flowverdict, floorverdict, mapverdict, fontverdict
and the nine other 2026-12-17 verdict tools.
MIT (c) Md Nazmul Haque (Naz Neural Labs)
