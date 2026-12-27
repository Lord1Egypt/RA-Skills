# solarverdict — rooftop solar layout + yield estimate for AI agents

![solarverdict demo](examples/demo.png)

How many panels fit on this roof, how much will they make, when does it pay back? One tiny pure-Rust binary (462 KB, zero crates,
no downloads, works offline): JSON spec in, picture + JSON verdict out.
Built for AI agents first — CLI, MCP server and agent skill included —
and equally usable by a human in a terminal.

PVsyst needs at least 2 GB free disk (vendor requirements, checked 2026-12-16); Aurora Solar is paid SaaS. Neither is drivable by an AI agent from a JSON spec.

## Quick start

```bash
cargo build --release          # binary: target/release/solarverdict
./target/release/solarverdict demo --out layout.png
./target/release/solarverdict design spec.json --out layout.png
```

Exit code 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is a single JSON verdict; warnings and failures are always explicit.

## Worked example (S4-style: spec -> verdict)

Demo spec (`examples/demo.json`): 10 x 11.15 m Dhaka roof (two obstacles), 550 W panels, 4.5 peak-sun-hours, 18% system loss. Result: **25 panels (landscape), 13.75 kWp, ~1544 kWh/month, bill offset 91%, payback 5.7 years, DC/AC 1.15**, verdict PASS.

The full demo spec is `examples/demo.json`; the picture above is its output.
Every number in the verdict traces back to that spec — change an input and
the verdict changes with it. Nothing is looked up online and no data is
invented to fill gaps.

## What it does

- Roof layout with obstacles removed; portrait and landscape both tried, the better fit wins
- Row pitch from tilt + winter-noon sun elevation (90 - |lat| - 23.44), so rows do not shade each other
- Yield from YOUR peak-sun-hours and YOUR system-loss % — no weather data is invented
- Bill offset, payback, DC/AC ratio checks; north-facing (N hemisphere) and absurd-payback warnings
- Layout PNG with obstacles, panels, north arrow; JSON verdict with inputs echoed for audit

## Honest limits

Estimate only, not a guarantee. Shading from buildings/trees, cable losses and dust are only in the number if you put them in system_loss_percent. Roof load capacity and all electrical work must be verified by licensed professionals. Different from ClawHub's solar-quote-verifier, which checks quotes; this designs the layout.

## MCP server

```bash
cargo build --release   # MCP spawns the compiled binary
node mcp-server.mjs     # stdio, tool: design_solar (path or specJson)
```

## Agent skill

`skill/solarverdict/SKILL.md` — drop into Claude Code / Cursor / any agent
that reads skills. It states the agent rules, including never inventing
inputs and never softening a FAIL.

## Tests

Demo run 3x byte-identical (stdout + picture). Edge cases covered:
tiny roof -> 0 panels FAIL; negative roof -> error; bad lat -> error; yield = kWp*PSH*(1-loss)*365 hand-check. Bad input exits 2 with a clear
message; a FAIL verdict exits 1.

Siblings: domverdict, flowverdict, floorverdict, mapverdict, fontverdict
and the nine other 2026-12-17 verdict tools.
MIT (c) Md Nazmul Haque (Naz Neural Labs)
