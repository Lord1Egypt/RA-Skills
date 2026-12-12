---
name: contractor-license-lookup-mcp
description: "MCP server for Contractor License Lookup. Look up contractor licenses or list licensed contractors by trade and city from the California, Texas, Washington, Oregon, and Louisiana state boards: license number, status, expiration, classifications, owners, a. Use when you want an AI agent to call the Contractor License Lookup MCP server (lookup_contractor_licenses) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Contractor License Lookup MCP"
  source: "https://github.com/mambalabsdev/mcp-contractor-license-lookup"
  npm: "@mambalabsdev/mcp-contractor-license-lookup"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Contractor License Lookup MCP

## What this does

Two modes:

- **list**: give `states` and `trades` (for example CA and roofing), optionally `cities` or a `county`. You get one row per licensed contractor with license number, status, expiration date, classifications, owners or qualifying parties, address, and phone.
- **lookup**: give `lookups`, one per line, for example `WA | 04CONCL862CR` or `LA | Acadian Builders`. You get the matching license with its status.

States covered: California (CSLB Data Portal lists), Texas (TDLR open data), Washington (Labor and Industries open data), Oregon (CCB open data), and Louisiana (LSLBC public search). California name and number lookups work only inside a trade list, because the CSLB license check page uses a reCAPTCHA. Each search ends with one free summary row. All of the work runs on Apify. This package is a thin client that starts the actor run, waits for it, and hands back the dataset rows.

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
    "mamba-contractor-license-lookup": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-contractor-license-lookup"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `lookup_contractor_licenses`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and booleans are sent as strings.

| Input | Type | Description |
|---|---|---|
| `mode` | string | list (default) or lookup |
| `states` | array | CA, TX, WA, OR, LA |
| `trades` | array | List mode. Trade words |
| `cities` | array | List mode. Cities, searched separately |
| `county` | string | List mode. County (CA, TX, OR) |
| `business_name` | string | List mode: name filter. Lookup mode: one more name |
| `lookups` | array | Lookup mode. Lines such as `WA \| 04CONCL862CR` |
| `license_number` | string | Lookup mode. One more license number |
| `active_only` | string | true or false. Default true |
| `include_owners` | string | Washington principals. Default true |
| `max_results` | string | Rows per search, up to 5000 |
| `max_charge_usd` | string | Optional cost cap for the run |
| `proxy_mode` | string | auto or residential. Default auto |

## Example prompts

- "List the licensed roofing contractors in San Diego County, California."
- "Is Washington contractor license 04CONCL862CR active, and who are the principals?"
- "Find licensed HVAC contractors in Austin, Texas, with their phone numbers."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `license-row`, per license returned | $0.004 | $0.0038 | $0.0036 | $0.0034 |
| `apify-actor-start`, per run start | $0.0005 | $0.0005 | $0.0005 | $0.0005 |

Search summary rows, and skipped, blocked, and no result rows, are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-contractor-license-lookup
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-contractor-license-lookup
- Publisher: Mamba Labs (mambalabsdev)
