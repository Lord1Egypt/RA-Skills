---
name: growverdict
description: Plan a garden or rooftop layout from plot size, beds, paths, obstacles and plant spacing data. Returns plant counts, water per day, soil volume, cost estimate, shadow/crowding warnings and a layout PNG. Use when a user asks how many plants fit, garden layout, or rooftop garden planning.
---

# growverdict — garden / rooftop layout, plant counts and water

Zero-crate Rust binary. Build once: `cargo build --release`
(binary at `target/release/growverdict`), or run `./growverdict` if provided.

```bash
growverdict plan spec.json --out layout.png
growverdict demo --out layout.png
growverdict --help
```

Exit 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is one JSON verdict; the picture/file is written to `--out`.

## Rules for the agent
- Every number must come from the user's spec. Never invent inputs
  (prices, tables, weather, plant data) to fill gaps — ask or state the gap.
- Report warnings/failures exactly as returned; do not soften a FAIL.
- Plant facts come from your spec; none are invented. Whether plants thrive depends on soil and climate, which this does not check. The shadow picture is a single-angle model; real shade moves with season and hour.
- MCP: `node mcp-server.mjs`, tool `plan_garden` (path or specJson).
  It spawns the compiled binary; build first.
