---
name: capital-equipment
description: "CapNetEq research tools over MCP: convert geochem assay units (%, ppm, ppb, g/t, oz/ton, oxides), QA/QC a handheld XRF export, calculate drill-hole intercepts, and search an index of over 10,000 lab instruments at more than 850 facilities. Free, read-only, no sign-in."
homepage: https://capneteq.com/tools
metadata: {"openclaw": {"emoji": "🔬", "requires": {"env": []}, "homepage": "https://capneteq.com/tools"}}
---

# 🔬 CapNetEq research tools

Four free, read-only tools from [CapNetEq](https://capneteq.com), served at the
remote MCP endpoint `https://capneteq.com/api/mcp` (Streamable HTTP, no sign-in).

## When to use

- **Assay units:** "What is 0.25 oz/ton in g/t?", "Convert this column of ppb to ppm", "6.9% Fe2O3 as Fe?" → `geochem_unit_converter`
- **XRF QA/QC:** the user pastes or attaches a handheld XRF CSV export and asks about precision, blanks, repeats, drift or standard recovery → `xrf_results_checker`
- **Drill intercepts:** a hole's from/to/grade table and a cut-off → `drill_intercept_calculator`
- **Finding an instrument:** "Where is there a Titan Krios?", "Orbitrap near Toronto" → `search_equipment`

Each answer has the same numbers as the tool's page on capneteq.com and links to
it. Missing input comes back as an error that lists what is needed: ask the user
for it rather than guessing.

## Setup

Connect the server once, then check it:

```bash
openclaw mcp add capneteq \
  --url https://capneteq.com/api/mcp \
  --transport streamable-http
openclaw mcp doctor capneteq --probe
```

Or in config (`mcp.servers`):

```json5
{
  mcp: {
    servers: {
      capneteq: {
        url: "https://capneteq.com/api/mcp",
        transport: "streamable-http",
        enabled: true,
      },
    },
  },
}
```

No sign-in or headers are needed.

Without MCP configuration, the endpoint also answers plain JSON-RPC over HTTPS:

```bash
curl -s https://capneteq.com/api/mcp \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"geochem_unit_converter","arguments":{"value":0.25,"from":"ozst","to":"gt"}}}'
```

## Limits and privacy

Free and read-only; nothing you send is stored (logs hold the method, tool name,
client, status and duration only). 30 requests a minute per IP (going over blocks that IP for 10 minutes), 256 KB per
request, 2,000 rows per pasted table, 25 search results.

The old endpoint (`us-central1-capital-equipment-dev.cloudfunctions.net/mcpServer/mcp`)
is retired, along with its booking, pricing and account tools.
