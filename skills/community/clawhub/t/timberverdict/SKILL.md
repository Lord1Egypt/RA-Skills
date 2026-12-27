---
name: timberverdict
description: Generate a furniture cut list (table, bed frame, bookshelf) from dimensions and pack pieces onto boards. Returns pieces, boards needed, waste percent, cost estimate, warnings and a board-layout PNG. Use when a user asks what to cut for a table/bed/shelf or how many boards they need.
---

# timberverdict — furniture cut list + board packing

Zero-crate Rust binary. Build once: `cargo build --release`
(binary at `target/release/timberverdict`), or run `./timberverdict` if provided.

```bash
timberverdict plan spec.json --out layout.png
timberverdict demo --out layout.png
timberverdict --help
```

Exit 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is one JSON verdict; the picture/file is written to `--out`.

## Rules for the agent
- Every number must come from the user's spec. Never invent inputs
  (prices, tables, weather, plant data) to fill gaps — ask or state the gap.
- Report warnings/failures exactly as returned; do not soften a FAIL.
- No load guarantee. Span/sag warnings are stated rules of thumb, not engineering. Wood species, joint strength and moisture movement are not modelled. Check joints with an experienced carpenter for heavy use; wear safety gear when cutting.
- MCP: `node mcp-server.mjs`, tool `plan_furniture` (path or specJson).
  It spawns the compiled binary; build first.
