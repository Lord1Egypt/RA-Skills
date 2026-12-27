---
name: molverdict
description: Draw molecule structure pictures from SMILES and compute formula, molar mass, atom/bond/ring and rotatable-bond counts. Single molecule via draw, several via grid spec. Returns PNG/SVG plus JSON. Use when a user gives a SMILES string or asks for a molecule diagram, formula or molar mass.
---

# molverdict — SMILES to molecule structure picture + formula/mass

Zero-crate Rust binary. Build once: `cargo build --release`
(binary at `target/release/molverdict`), or run `./molverdict` if provided.

```bash
molverdict grid spec.json --out molecule.png
molverdict demo --out molecule.png
molverdict --help
```

Exit 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is one JSON verdict; the picture/file is written to `--out`.

## Rules for the agent
- Every number must come from the user's spec. Never invent inputs
  (prices, tables, weather, plant data) to fill gaps — ask or state the gap.
- Report warnings/failures exactly as returned; do not soften a FAIL.
- For study/report pictures, not medical or chemical decisions. No 3D structure, no reaction prediction, no name-to-structure. Very complex molecules may lay out poorly; stereochemistry markers are accepted but not drawn.
- MCP: `node mcp-server.mjs`, tool `draw_molecule` (path or specJson).
  It spawns the compiled binary; build first.
