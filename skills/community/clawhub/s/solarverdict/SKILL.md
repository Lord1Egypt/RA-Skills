---
name: solarverdict
description: Design a rooftop solar layout from a JSON spec (roof, obstacles, panel, location, peak-sun-hours, tariff/cost). Returns panel count, kWp, monthly/yearly kWh estimate, bill offset, payback, DC/AC ratio, warnings, and a layout PNG. Use when a user asks how many solar panels fit on a roof or what a system would generate/pay back.
---

# solarverdict — rooftop solar layout + yield estimate

Zero-crate Rust binary. Build once: `cargo build --release`
(binary at `target/release/solarverdict`), or run `./solarverdict` if provided.

```bash
solarverdict design spec.json --out layout.png
solarverdict demo --out layout.png
solarverdict --help
```

Exit 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is one JSON verdict; the picture/file is written to `--out`.

## Rules for the agent
- Every number must come from the user's spec. Never invent inputs
  (prices, tables, weather, plant data) to fill gaps — ask or state the gap.
- Report warnings/failures exactly as returned; do not soften a FAIL.
- Estimate only, not a guarantee. Shading from buildings/trees, cable losses and dust are only in the number if you put them in system_loss_percent. Roof load capacity and all electrical work must be verified by licensed professionals. Different from ClawHub's solar-quote-verifier, which checks quotes; this designs the layout.
- MCP: `node mcp-server.mjs`, tool `design_solar` (path or specJson).
  It spawns the compiled binary; build first.
