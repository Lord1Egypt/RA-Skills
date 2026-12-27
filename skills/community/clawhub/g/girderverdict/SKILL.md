---
name: girderverdict
description: Analyze a beam (simply supported, cantilever, overhang) with point and uniform loads. Returns reactions, max shear/moment with positions, deflection vs span-ratio limit, and a diagram PNG with SFD/BMD/deflection. Use when a user asks beam reactions, shear/moment diagrams or deflection.
---

# girderverdict — beam reactions, shear, moment, deflection

Zero-crate Rust binary. Build once: `cargo build --release`
(binary at `target/release/girderverdict`), or run `./girderverdict` if provided.

```bash
girderverdict analyze spec.json --out diagram.png
girderverdict demo --out diagram.png
girderverdict --help
```

Exit 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is one JSON verdict; the picture/file is written to `--out`.

## Rules for the agent
- Every number must come from the user's spec. Never invent inputs
  (prices, tables, weather, plant data) to fill gaps — ask or state the gap.
- Report warnings/failures exactly as returned; do not soften a FAIL.
- Learning and preliminary checking only — not a structural design certification. No code checks, reinforcement or seismic design. Units are metres/kN; mixing units gives wrong answers, so inputs are echoed in the JSON.
- MCP: `node mcp-server.mjs`, tool `analyze_beam` (path or specJson).
  It spawns the compiled binary; build first.
