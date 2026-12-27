# starverdict — sky chart for your place and time for AI agents

![starverdict demo](examples/demo.png)

Lat/lon and time in, tonight's sky chart, Moon phase and planets out. One tiny pure-Rust binary (480 KB, zero crates,
no downloads, works offline): JSON spec in, picture + JSON verdict out.
Built for AI agents first — CLI, MCP server and agent skill included —
and equally usable by a human in a terminal.

Stellarium's Windows installer is about 466 MB (checked 2026-12-16) and is a GUI. This answers 'what is up tonight from here?' from a spec an agent can pass.

## Quick start

```bash
cargo build --release          # binary: target/release/starverdict
./target/release/starverdict demo --out sky.png
./target/release/starverdict chart spec.json --out sky.png
starverdict chart --lat 23.81 --lon 90.41 --at 2026-12-17T20:00+06:00 --out sky.png
```

Exit code 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is a single JSON verdict; warnings and failures are always explicit.

## Worked example (S4-style: spec -> verdict)

Demo: Dhaka (23.81, 90.41), 2026-12-17 20:00 +06. Result: **42 bright stars up, Saturn at 61 deg altitude, Moon first quarter 60% lit, sunset ~17:18, fully dark ~18:39**, verdict PASS.

The full demo spec is `examples/demo.json`; the picture above is its output.
Every number in the verdict traces back to that spec — change an input and
the verdict changes with it. Nothing is looked up online and no data is
invented to fill gaps.

## What it does

- Bright-star catalog (70 stars, J2000) with constellation lines; zenith-centred chart, N up, E left as when looking up
- Altitude/azimuth from lat/lon + datetime with timezone; limiting magnitude filter
- Moon phase, illumination % and age from the synodic cycle; phase drawn on the chart
- Naked-eye planets Mercury-Saturn via JPL approximate Keplerian elements
- Sunset and astronomical-dark estimates; daytime/twilight/bright-Moon verdicts

## Honest limits

Low-precision positions: fine for naked-eye planning, not telescope pointing. Catalog is bright stars only. Cloud cover and light pollution are unknown. Sunset ignores the equation of time (a few minutes).

## MCP server

```bash
cargo build --release   # MCP spawns the compiled binary
node mcp-server.mjs     # stdio, tool: chart_sky (path or specJson)
```

## Agent skill

`skill/starverdict/SKILL.md` — drop into Claude Code / Cursor / any agent
that reads skills. It states the agent rules, including never inventing
inputs and never softening a FAIL.

## Tests

Demo run 3x byte-identical (stdout + picture). Edge cases covered:
2024-04-08 eclipse = new moon ~0%; midday -> Sun up warning; bad lat -> error. Bad input exits 2 with a clear
message; a FAIL verdict exits 1.

Siblings: domverdict, flowverdict, floorverdict, mapverdict, fontverdict
and the nine other 2026-12-17 verdict tools.
MIT (c) Md Nazmul Haque (Naz Neural Labs)
