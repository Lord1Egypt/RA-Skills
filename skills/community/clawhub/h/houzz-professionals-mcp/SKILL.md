---
name: houzz-professionals-mcp
description: "MCP server for Houzz Professionals Directory: contractors and home services pros by category and city from Houzz. Use when you want an AI agent to call the Houzz Professionals MCP server (find_houzz_professionals) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Houzz Professionals MCP"
  source: "https://github.com/mambalabsdev/mcp-houzz-professionals"
  npm: "@mambalabsdev/mcp-houzz-professionals"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Houzz Professionals MCP

## What this does

Takes Houzz categories and US or Canadian cities, or Houzz directory URLs, and returns one row per professional listed, with phone, address, rating, review count, and typical job cost.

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
    "mamba-houzz-professionals": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-houzz-professionals"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_houzz_professionals`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `categories` | array | no | Houzz professional categories, such as general contractor, plumber, roofer, interior designer, kitchen remodelers, or a Houzz category slug such as general-contractor. One search per category per place. Houzz has 64 categories; a name Houzz does not know returns a free summary row. |
| `locations` | array | no | US or Canadian cities as City, ST, for example Denver, CO or Toronto, ON. Put each place on its own line. A place Houzz does not recognize, or resolves to a different city, returns a free summary row. |
| `start_urls` | array | no | Optional. Houzz directory pages, for example https://www.houzz.com/professionals/general-contractor/c/Denver--CO. Profile pages are not read. |
| `max_results_per_search` | number | no | Professional rows to return for each category and place, or each URL, counting sponsored cards when they are included. Houzz lists 15 organic professionals a page. Default 15, maximum 1500. |
| `include_sponsored` | boolean | no | yes (default) returns the paid placements Houzz mixes into the results, labeled sponsored and without a rank. no returns organic results only. |
| `dedupe` | boolean | no | yes (default) returns each professional once per run, so a professional found by two searches, or shown again as a sponsored card on a later page, is charged once. no returns it again each time, charged each time. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find 30 general contractors in Denver, CO on Houzz with their phone numbers."
- "List kitchen remodelers in Austin, TX on Houzz rated 4.5 or higher."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `pro-row`, one professional | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.004 | $0.004 | $0.004 | $0.004 |

Summary rows and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-houzz-professionals
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-houzz-professionals
- Publisher: Mamba Labs (mambalabsdev)
