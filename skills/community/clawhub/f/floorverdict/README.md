# floorverdict — floor plan engine for AI agents

floorverdict is a floor plan engine built for AI agents, now also as a pure-Rust zero-crate binary (447 KB, `cargo build --release`, brief mode). The Node version below adds spec-JSON input and MCP.
one command turns a brief like `3bed 2bath 1200sqft 2floor` (or a spec
JSON) into a dimensioned SVG + DXF floor plan with furniture, column
positions, engineering checks and a construction cost estimate. 23.6 KB
total, downloads nothing, works offline.

Heavy incumbents (AutoCAD, SketchUp, Sweet Home 3D) are GUI apps an
agent cannot drive headlessly. floorverdict is the tiny declarative
alternative: spec in, plan + verdict out.

## Quick start

```bash
node floorverdict.mjs --brief "3bed 2bath 1200sqft 2floor" plan.svg
node floorverdict.mjs spec.json plan.svg   # also writes plan.dxf
```

Exit code 0 ok/warn, 1 fail, 2 unreadable. Output is JSON: verdict,
findings, total area, BOQ, services counts.

## What it checks

- Room overlaps, duplicate rooms, doors/windows off their wall,
  rooms with no door, narrow doors
- BNBC 2020 habitable room size (≥9.5 sqm, width ≥2.9 m)
- Light & ventilation (window area vs 8% of floor area)
- Seismic plan-shape risks: aspect ratio over 3:1, irregular/L-shaped
  plans, long spans over 20 ft, plumbing spread, main exit width
- Stair design (risers/treads), column grid positions, roof drainage,
  foundation and setback notes

## BOQ cost estimate

Bangladesh 2026 thumb rules (checked 2026-12-16): rod 4.5 kg/sqft,
cement 0.4 bag/sqft, bricks 10/sqft; grey structure Tk 1,750–2,350/sqft,
standard finish Tk 2,200–3,600/sqft. Estimate only — excludes land,
approvals and VAT. Verify prices the week you buy.

## Honest limits

Layout generation is a simple two-row grid with hallway; no L-shaped
rooms yet. Seismic checks flag plan-shape risk only — this tool does
not replace a structural engineer or a soil test, and no plan here is
claimed earthquake-proof.

## MCP server

```bash
node mcp-server.mjs   # stdio, tool: plan_floor (brief or path)
```

## Agent skill

`skill/floorverdict/SKILL.md` — drop into Claude Code / Cursor / any
agent that reads skills.

## FAQ

**Does it need AutoCAD?** No. SVG opens anywhere; DXF imports into CAD.
**Is the cost a quote?** No, a dated estimate with sources in the code.
**Can I check my own plan?** Yes — write the spec JSON and run it.

Siblings: domverdict (website checker), flowverdict (n8n checker).
MIT © Md Nazmul Haque (Naz Neural Labs)
