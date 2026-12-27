---
name: wireverdict
description: Design a home electrical load schedule and single-line diagram from circuits and loads, using user-supplied breaker sizes and wire ampacity table. Returns total/demand load, currents, breaker and wire per circuit, voltage-drop checks, FAIL/WARN verdict and SLD PNG. Use when a user asks house wiring load, breaker size, wire size or single-line diagram.
---

# wireverdict — home electrical load schedule + single-line diagram

Zero-crate Rust binary. Build once: `cargo build --release`
(binary at `target/release/wireverdict`), or run `./wireverdict` if provided.

```bash
wireverdict design spec.json --out sld.png
wireverdict demo --out sld.png
wireverdict --help
```

Exit 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is one JSON verdict; the picture/file is written to `--out`.

## Rules for the agent
- Every number must come from the user's spec. Never invent inputs
  (prices, tables, weather, plant data) to fill gaps — ask or state the gap.
- Report warnings/failures exactly as returned; do not soften a FAIL.
- Planning aid only, not certified design. Breaker and ampacity tables are yours — a wrong table gives a wrong answer. Earthing and protection coordination are not covered. Real work needs a licensed electrician and local code (e.g. BNBC).
- MCP: `node mcp-server.mjs`, tool `design_wiring` (path or specJson).
  It spawns the compiled binary; build first.
