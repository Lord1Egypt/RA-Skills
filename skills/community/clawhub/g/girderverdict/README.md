# girderverdict — beam reactions, shear, moment, deflection for AI agents

![girderverdict demo](examples/demo.png)

Span and loads in, textbook-clean SFD/BMD/deflection picture and numbers out. One tiny pure-Rust binary (461 KB, zero crates,
no downloads, works offline): JSON spec in, picture + JSON verdict out.
Built for AI agents first — CLI, MCP server and agent skill included —
and equally usable by a human in a terminal.

SAP2000 installs at 6 GB and wants at least 16 GB RAM, 64 GB recommended (CSI America, checked 2026-12-16). This is the learning/preliminary-check step an agent can run from a spec.

## Quick start

```bash
cargo build --release          # binary: target/release/girderverdict
./target/release/girderverdict demo --out diagram.png
./target/release/girderverdict analyze spec.json --out diagram.png
```

Exit code 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is a single JSON verdict; warnings and failures are always explicit.

## Worked example (S4-style: spec -> verdict)

Demo: 6 m simply supported, 20 kN at centre + 5 kN/m UDL, E=200 GPa, I=8e-5 m4. Result: **RA=RB=25 kN, max moment 52.5 kNm at 3 m, deflection 10.9 mm** (deflection 10.9mm within span/250 = 24.0mm), verdict PASS.

The full demo spec is `examples/demo.json`; the picture above is its output.
Every number in the verdict traces back to that spec — change an input and
the verdict changes with it. Nothing is looked up online and no data is
invented to fill gaps.

## What it does

- Simply supported, cantilever and overhang beams; point loads and UDLs, combined freely
- Reactions by equilibrium; shear/moment sampled at 2000 stations; maxima with positions
- Deflection by double integration of M/EI when you give E and I; checked against your span/ratio limit
- One-page diagram: beam with loads/supports, SFD, BMD, deflection shape, all labelled
- Verified against textbook cases: PL/4, wL^2/8, PL^3/48EI, PL^3/3EI come out exact

## Honest limits

Learning and preliminary checking only — not a structural design certification. No code checks, reinforcement or seismic design. Units are metres/kN; mixing units gives wrong answers, so inputs are echoed in the JSON.

## MCP server

```bash
cargo build --release   # MCP spawns the compiled binary
node mcp-server.mjs     # stdio, tool: analyze_beam (path or specJson)
```

## Agent skill

`skill/girderverdict/SKILL.md` — drop into Claude Code / Cursor / any agent
that reads skills. It states the agent rules, including never inventing
inputs and never softening a FAIL.

## Tests

Demo run 3x byte-identical (stdout + picture). Edge cases covered:
SS point: P/2, PL/4, PL^3/48EI=5.625mm; SS UDL: wL/2, wL^2/8=22.5; cantilever: PL=40, PL^3/3EI=13.33mm; load outside beam -> error; overhang smoke. Bad input exits 2 with a clear
message; a FAIL verdict exits 1.

Siblings: domverdict, flowverdict, floorverdict, mapverdict, fontverdict
and the nine other 2026-12-17 verdict tools.
MIT (c) Md Nazmul Haque (Naz Neural Labs)
