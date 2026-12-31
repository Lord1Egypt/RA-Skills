# aesthete-agent MCP server

Expose the aesthete-agent color engine as MCP tools — usable from Claude Desktop, Cursor, and any MCP client.

## Run

```bash
uvx --from "git+https://github.com/docsor1212/aesthete-agent#subdirectory=mcp" aesthete-agent-mcp
```

Or with a local FastMCP environment: `python mcp/server.py` (stdio).

From PyPI: `uvx aesthete-agent-mcp` (self-contained wheel; engine bundled).

## Tools

| Tool | What it does |
|---|---|
| `palette_match(brief, limit, no_flags)` | Rank the 119-palette evidence library for a natural-language brief (register auto-detect + learned preferences) |
| `palette_harmony(base, mode, theme)` | OKLCH harmony generation (7 rules × light/dark) |
| `palette_score(palette)` | 5-dimension scorecard /20 with P0-P3 findings |
| `palette_report(palette)` | One-shot acceptance artifact: contrast / color-blind / AI-slop / scorecard |
| `palette_contrast(fg, bg, method)` | WCAG ratio or APCA Lc (WCAG 3 draft) for one pair |
| `palette_matrix(palette, method, recommend)` | Full pairwise contrast matrix (WCAG or APCA) + best-pair recommendation |
| `palette_blind(palette)` | Protanopia/deuteranopia/tritanopia simulation with collision flags |
| `palette_semantic(count, base)` | Color-blind-safe categorical colors for charts |
| `palette_chartpal(kind, palette, theme, series)` | Chart palette derivation: categorical (CVD-optimized) / sequential / diverging |
| `palette_themes()` | List named theme packs (colors + fonts + voice + use-when) |
| `palette_theme(name, fmt)` | Emit a named theme as CSS custom properties (or JSON) |
| `palette_export(palette, fmt)` | css / tailwind / json / svg / w3c (Design Tokens) / context (LLM-ready) |
| `palette_tokens(palette, theme, name, dark)` | Full semantic design-token sheet (CSS + JSON) |
| `palette_visualize(palette, out, theme)` | Render the palette into 6 realistic UI scenes |
| `palette_directions(brief, registers, n)` | Cross-register whole-page design directions |
| `palette_evidence(page, palette, render, out)` | Evidence dossier for a finished page: four mechanical gates + static lint |
| `palette_audit(page, palette, floor, out)` | Mechanical audit of an existing page against a palette (drift + contrast + type) |
| `palette_typescale(base, ratio, name)` | CJK-friendly modular type scale (12px floor, line-height pairing) |
| `palette_qc(image, tokens, palette, bg)` | Reconcile a rendered screenshot against declared tokens / palette |
| `palette_slop(palette)` | AI-slop signature detection (median-trap hexes, purple gradients, flat lightness) |
| `palette_narrate(palette, theme, name, out)` | Measured-numbers bilingual rationale from the report gates |

## Client config (Claude Desktop example)

```json
{
  "mcpServers": {
    "aesthete-agent": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/docsor1212/aesthete-agent#subdirectory=mcp", "aesthete-agent-mcp"]
    }
  }
}
```

Zero keys, zero telemetry. The engine runs fully offline; only `palette_*_extract`-style image tools require Pillow (not exposed here).

## Self-check

```bash
python mcp/server.py --check   # engine selftest + fastmcp availability
```
