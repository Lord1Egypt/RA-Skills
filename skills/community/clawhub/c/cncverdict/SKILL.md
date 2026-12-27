---
name: cncverdict
description: Turn sign text or simple shapes (rectangle, frame, circle, star, drill holes) into GRBL G-code with a safety verdict and preview PNG. Checks board/machine bounds and cut depth vs material thickness, splits depth into passes, estimates time. Use when a user wants CNC/laser engraving or cutting G-code for a sign or simple shape.
---

# cncverdict — CNC/laser sign + shape toolpaths to GRBL G-code

Zero-crate Rust binary. Build once: `cargo build --release`
(binary at `target/release/cncverdict`), or run `./cncverdict` if provided.

```bash
cncverdict make spec.json --out job.gcode
cncverdict demo --out job.gcode
cncverdict --help
```

Exit 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is one JSON verdict; the picture/file is written to `--out`.

## Rules for the agent
- Every number must come from the user's spec. Never invent inputs
  (prices, tables, weather, plant data) to fill gaps — ask or state the gap.
- Report warnings/failures exactly as returned; do not soften a FAIL.
- Generates and checks files only; it never drives a machine. Air-cut first (run with no material) and check work zero. Feed/speed for your material and bit are your responsibility — the tool only flags absurd values.
- MCP: `node mcp-server.mjs`, tool `make_cnc_job` (path or specJson).
  It spawns the compiled binary; build first.
