---
name: patternverdict
description: Draft sewing pattern pieces (shirt, dress, pants) from body measurements in cm. Returns piece sizes/cut counts, fabric length estimate, grading table, warnings, a layout PNG, true-scale SVG and tiled print PDF with 10cm test square. Use when a user wants a sewing pattern from measurements or asks how much fabric a garment needs.
---

# patternverdict — sewing pattern drafting from measurements

Zero-crate Rust binary. Build once: `cargo build --release`
(binary at `target/release/patternverdict`), or run `./patternverdict` if provided.

```bash
patternverdict draft spec.json --out pattern.png
patternverdict demo --out pattern.png
patternverdict --help
```

Exit 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is one JSON verdict; the picture/file is written to `--out`.

## Rules for the agent
- Every number must come from the user's spec. Never invent inputs
  (prices, tables, weather, plant data) to fill gaps — ask or state the gap.
- Report warnings/failures exactly as returned; do not soften a FAIL.
- A starting block, not a fit guarantee: body-shape differences no formula captures. Sew a muslin/toile in cheap fabric before cutting good cloth, and measure the PDF test square (must be exactly 10 cm) before trusting print scale.
- MCP: `node mcp-server.mjs`, tool `draft_pattern` (path or specJson).
  It spawns the compiled binary; build first.
