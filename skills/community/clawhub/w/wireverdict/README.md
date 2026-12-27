# wireverdict — home electrical load schedule + single-line diagram for AI agents

![wireverdict demo](examples/demo.png)

Load list in, circuit currents, breaker/wire picks from YOUR tables, and an SLD out. One tiny pure-Rust binary (476 KB, zero crates,
no downloads, works offline): JSON spec in, picture + JSON verdict out.
Built for AI agents first — CLI, MCP server and agent skill included —
and equally usable by a human in a terminal.

ETAP / AutoCAD Electrical-class tools are heavyweight GUI suites. This is the planning step before the electrician, drivable by an agent from a JSON load list.

## Quick start

```bash
cargo build --release          # binary: target/release/wireverdict
./target/release/wireverdict demo --out sld.png
./target/release/wireverdict design spec.json --out sld.png
```

Exit code 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is a single JSON verdict; warnings and failures are always explicit.

## Worked example (S4-style: spec -> verdict)

Demo: 3-room home, 230 V single phase, demand factor 0.8. Result: **connected 6568 W, demand 5254 W = 25.4 A, main breaker 32 A**, 5 circuits sized from the demo tables, verdict PASS.

The full demo spec is `examples/demo.json`; the picture above is its output.
Every number in the verdict traces back to that spec — change an input and
the verdict changes with it. Nothing is looked up online and no data is
invented to fill gaps.

## What it does

- Connected load, demand load (your demand factor), total current for 1- or 3-phase with your power factor
- Per-circuit current; breaker = next size at/above current from YOUR breaker list
- Wire = smallest in YOUR ampacity table that the breaker protects; FAIL if none exists or demand exceeds service amps
- Voltage-drop estimate from your cable length and ohm/m, checked against your limit
- Single-line diagram PNG: supply, main breaker, busbar, circuit breakers, wire sizes, loads

## Honest limits

Planning aid only, not certified design. Breaker and ampacity tables are yours — a wrong table gives a wrong answer. Earthing and protection coordination are not covered. Real work needs a licensed electrician and local code (e.g. BNBC).

## MCP server

```bash
cargo build --release   # MCP spawns the compiled binary
node mcp-server.mjs     # stdio, tool: design_wiring (path or specJson)
```

## Agent skill

`skill/wireverdict/SKILL.md` — drop into Claude Code / Cursor / any agent
that reads skills. It states the agent rules, including never inventing
inputs and never softening a FAIL.

## Tests

Demo run 3x byte-identical (stdout + picture). Edge cases covered:
lights 468W/(230*0.9)=2.26A hand-check; demand > service FAIL; no wire protects breaker FAIL; negative watt -> error. Bad input exits 2 with a clear
message; a FAIL verdict exits 1.

Siblings: domverdict, flowverdict, floorverdict, mapverdict, fontverdict
and the nine other 2026-12-17 verdict tools.
MIT (c) Md Nazmul Haque (Naz Neural Labs)
