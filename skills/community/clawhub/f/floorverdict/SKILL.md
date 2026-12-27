---
name: floorverdict
description: Generate and check floor plans from a brief ("3bed 2bath 1200sqft") or spec JSON. Returns SVG + DXF plan, validation findings (overlap, BNBC 2020 room sizes, light/ventilation, seismic plan-shape risks, long spans), BOQ material/cost estimate in BDT, and services counts. Use when a user wants a house/apartment floor plan, layout check, or construction cost estimate.
---

# Floor-plan engine

Zero dependencies, offline. Units feet.

```bash
node floorverdict.mjs --brief "3bed 2bath 1200sqft" plan.svg   # + plan.dxf
node floorverdict.mjs spec.json plan.svg
```

Exit 0 ok/warn, 1 fail, 2 unreadable.

## Rules for the agent
- BOQ is an estimate with dated Bangladesh thumb rules; never present
  it as a bill or quote. Prices move; tell the user to verify.
- Seismic checks flag plan-shape risk only. Never claim a plan is
  earthquake-proof; structural design + soil test need an engineer.
- MCP: node mcp-server.mjs, tool plan_floor (brief or path).
