---
name: starverdict
description: Make a sky chart for a latitude/longitude and datetime: visible bright stars and constellations, Moon phase/illumination, visible planets with altitude/azimuth, sunset and dark-from estimates, plus a chart PNG. Use when a user asks what stars/planets are visible tonight or about Moon phase.
---

# starverdict — sky chart for your place and time

Zero-crate Rust binary. Build once: `cargo build --release`
(binary at `target/release/starverdict`), or run `./starverdict` if provided.

```bash
starverdict chart spec.json --out sky.png
starverdict demo --out sky.png
starverdict --help
```

Exit 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is one JSON verdict; the picture/file is written to `--out`.

## Rules for the agent
- Every number must come from the user's spec. Never invent inputs
  (prices, tables, weather, plant data) to fill gaps — ask or state the gap.
- Report warnings/failures exactly as returned; do not soften a FAIL.
- Low-precision positions: fine for naked-eye planning, not telescope pointing. Catalog is bright stars only. Cloud cover and light pollution are unknown. Sunset ignores the equation of time (a few minutes).
- MCP: `node mcp-server.mjs`, tool `chart_sky` (path or specJson).
  It spawns the compiled binary; build first.
