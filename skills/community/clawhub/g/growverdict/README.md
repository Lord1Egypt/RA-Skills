# growverdict — garden / rooftop layout, plant counts and water for AI agents

![growverdict demo](examples/demo.png)

Plot and plant spacing in, layout, counts, water and shopping list out. One tiny pure-Rust binary (472 KB, zero crates,
no downloads, works offline): JSON spec in, picture + JSON verdict out.
Built for AI agents first — CLI, MCP server and agent skill included —
and equally usable by a human in a terminal.

SketchUp-class design software wants 6 GB disk / 8 GB RAM (Trimble, checked 2026-12-16) and knows nothing about plant spacing. This is the agent-drivable layout step with your own plant data.

## Quick start

```bash
cargo build --release          # binary: target/release/growverdict
./target/release/growverdict demo --out layout.png
./target/release/growverdict plan spec.json --out layout.png
```

Exit code 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is a single JSON verdict; warnings and failures are always explicit.

## Worked example (S4-style: spec -> verdict)

Demo: 8x10 m rooftop, tomato/chilli/lemon beds. Result: **75 plants** (Tomato 25, Chilli 47, Lemon 3), water 87.1 L/day, soil 13.85 m3, est cost 39050 BDT, verdict PASS.

The full demo spec is `examples/demo.json`; the picture above is its output.
Every number in the verdict traces back to that spec — change an input and
the verdict changes with it. Nothing is looked up online and no data is
invented to fill gaps.

## What it does

- Rectangular plot with beds, paths and obstacles; plants gridded by YOUR spacing per bed
- Canopy circles, north arrow, per-plant counts and shopping list with your prices
- Water total from your litre/day per plant; soil volume/cost from your depth and price
- Simple shadow model: tall plants cast h/tan(sun elevation) opposite your sun azimuth; sun-needing plants in shadow are flagged
- FAIL if a bed leaves the plot; crowding warning when canopy exceeds spacing

## Honest limits

Plant facts come from your spec; none are invented. Whether plants thrive depends on soil and climate, which this does not check. The shadow picture is a single-angle model; real shade moves with season and hour.

## MCP server

```bash
cargo build --release   # MCP spawns the compiled binary
node mcp-server.mjs     # stdio, tool: plan_garden (path or specJson)
```

## Agent skill

`skill/growverdict/SKILL.md` — drop into Claude Code / Cursor / any agent
that reads skills. It states the agent rules, including never inventing
inputs and never softening a FAIL.

## Tests

Demo run 3x byte-identical (stdout + picture). Edge cases covered:
bed outside plot FAIL; spacing 0 -> error; tomato hand-count 5x5=25. Bad input exits 2 with a clear
message; a FAIL verdict exits 1.

Siblings: domverdict, flowverdict, floorverdict, mapverdict, fontverdict
and the nine other 2026-12-17 verdict tools.
MIT (c) Md Nazmul Haque (Naz Neural Labs)
