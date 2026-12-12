---
name: us-building-permits-mcp
description: "MCP server for US Building Permits: city permits with contractor, value, and address. Use when you want an AI agent to call the Us Building Permits MCP server (search_building_permits) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Us Building Permits MCP"
  source: "https://github.com/mambalabsdev/mcp-us-building-permits"
  npm: "@mambalabsdev/mcp-us-building-permits"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Us Building Permits MCP

## What this does

Reads issued building permits from the open data portals of New York, Los Angeles, Chicago, San Francisco, Austin, and Seattle, filtered by date, value, and keywords, and returns one row per permit with the contractor where the city publishes one.

All of the work runs on Apify. This package is a thin client that starts the actor run, waits for it, and hands back the dataset rows.

## Requirements

| Requirement | Needed | Used for |
| --- | --- | --- |
| Apify account and API token (`APIFY_TOKEN`) | Required | The server runs the Mamba Labs actor on Apify, billed to your own account |
| Node.js 18 or newer | Required | Starts the MCP server with `npx` |

Missing a required item? Stop and tell the user what is missing. Keys come from the environment and are never written into a file, a prompt, or the output.

## Setup

Add the server to your MCP client config:

```json
{
  "mcpServers": {
    "mamba-us-building-permits": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-us-building-permits"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_building_permits`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `cities` | array | no | Cities to read: new-york, los-angeles, chicago, san-francisco, austin, seattle. Short names such as nyc, la, and sf also work. From Clay, put the column inside a one item list. |
| `issued_after` | string | no | Earliest issue date, as YYYY-MM-DD. Default: 30 days before the run. |
| `issued_before` | string | no | Latest issue date, as YYYY-MM-DD. Default: no end date. |
| `min_value_usd` | number | no | Only permits whose declared job value is at least this many US dollars, for example 50000. Permits with no declared value are left out when this is set. |
| `keywords` | array | no | Only permits whose description or type contains any of these words, for example roof, solar, new construction, pool. Case does not matter. |
| `with_contractor_only` | boolean | no | yes: only permits that list a contractor business. New York, Chicago, Austin, and Seattle publish contractors; Los Angeles and San Francisco do not, so they return a free note. Default no. |
| `max_permits_per_city` | number | no | Most permit rows per city, newest first. Default 100, up to 10000. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find building permits over $500,000 issued in Austin and Seattle in the last 30 days, with the contractor."
- "List roofing permits issued in Chicago since 2026-11-01 that name a contractor."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `permit-row`, one building permit | $0.0045 | $0.004275 | $0.00405 | $0.003825 |
| `apify-actor-start`, per run start | $0.007 | $0.007 | $0.007 | $0.007 |

Repeats, city summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-us-building-permits
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-us-building-permits
- Publisher: Mamba Labs (mambalabsdev)
