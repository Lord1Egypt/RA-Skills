# molverdict — SMILES to molecule structure picture + formula/mass for AI agents

![molverdict demo](examples/demo.png)

SMILES in, clean structure picture and exact formula/mass out. One tiny pure-Rust binary (520 KB, zero crates,
no downloads, works offline): JSON spec in, picture + JSON verdict out.
Built for AI agents first — CLI, MCP server and agent skill included —
and equally usable by a human in a terminal.

ChemDraw 25 installs at 1-4 GB (Revvity guide, 2025-05-22). This does the report/slide picture plus formula in a tiny binary an agent can call with a SMILES string.

## Quick start

```bash
cargo build --release          # binary: target/release/molverdict
./target/release/molverdict demo --out molecule.png
./target/release/molverdict grid spec.json --out molecule.png
molverdict draw "CC(=O)Oc1ccccc1C(=O)O" --out aspirin.png --name Aspirin
```

Exit code 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is a single JSON verdict; warnings and failures are always explicit.

## Worked example (S4-style: spec -> verdict)

Demo grid: Aspirin **C9H8O4**, 180.16 g/mol; Caffeine **C8H10N4O2**, 194.19 g/mol; Glucose **C6H12O6**, 180.16 g/mol; Benzene **C6H6**, 78.11 g/mol. Verdict PASS.

The full demo spec is `examples/demo.json`; the picture above is its output.
Every number in the verdict traces back to that spec — change an input and
the verdict changes with it. Nothing is looked up online and no data is
invented to fill gaps.

## What it does

- SMILES parser: atoms, -/=/# bonds, branches, ring digits, aromatic lowercase, bracket atoms with H count/charge
- Ring-first 2D layout (rings as regular polygons, fused rings share edges) so benzene/caffeine look right
- PNG (single or grid) + SVG; CPK colours or mono; double/triple/aromatic bonds drawn properly
- Molecular formula (Hill order), molar mass (CIAAW 2021 abridged weights), atom/bond/ring counts, rotatable-bond count (single, non-ring, non-terminal rule)
- Valence and malformed-SMILES errors are explicit, never a crash

## Honest limits

For study/report pictures, not medical or chemical decisions. No 3D structure, no reaction prediction, no name-to-structure. Very complex molecules may lay out poorly; stereochemistry markers are accepted but not drawn.

## MCP server

```bash
cargo build --release   # MCP spawns the compiled binary
node mcp-server.mjs     # stdio, tool: draw_molecule (path or specJson)
```

## Agent skill

`skill/molverdict/SKILL.md` — drop into Claude Code / Cursor / any agent
that reads skills. It states the agent rules, including never inventing
inputs and never softening a FAIL.

## Tests

Demo run 3x byte-identical (stdout + picture). Edge cases covered:
O -> H2O; C -> CH4; c1ccccc1 -> C6H6; CC(=O)Oc1ccccc1C(=O)O -> C9H8O4; CCO -> C2H6O; unclosed ring -> error; carbon 5 bonds -> valence warning. Bad input exits 2 with a clear
message; a FAIL verdict exits 1.

Siblings: domverdict, flowverdict, floorverdict, mapverdict, fontverdict
and the nine other 2026-12-17 verdict tools.
MIT (c) Md Nazmul Haque (Naz Neural Labs)
