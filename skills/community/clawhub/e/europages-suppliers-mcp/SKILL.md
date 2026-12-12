---
name: europages-suppliers-mcp
description: "MCP server for Europages Suppliers: B2B suppliers by product keyword and country from Europages. Use when you want an AI agent to call the Europages Suppliers MCP server (find_europages_suppliers) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Europages Suppliers MCP"
  source: "https://github.com/mambalabsdev/mcp-europages-suppliers"
  npm: "@mambalabsdev/mcp-europages-suppliers"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Europages Suppliers MCP

## What this does

Takes product keywords and countries, or Europages URLs, and returns one row per supplier with name, address, website, employee band, founding year, business type, and description. Company details add phone, VAT ID, product keywords, and coordinates.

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
    "mamba-europages-suppliers": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-europages-suppliers"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_europages_suppliers`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `keywords` | array | no | What the suppliers make or sell, for example packaging or olive oil. One search per keyword per country. |
| `countries` | array | no | Country names in English as Europages writes them in its URLs, for example germany, italy, united kingdom. Leave empty to search without a country filter; europages.co.uk then lists United Kingdom suppliers. |
| `start_urls` | array | no | Optional. Europages search pages (https://www.europages.co.uk/companies/...html) or company pages. A company page always returns a company details row. |
| `max_suppliers_per_search` | number | no | Suppliers to read for each keyword and country, or each search URL. Europages lists 30 per page. Default 30, maximum 900. |
| `include_details` | boolean | no | yes reads each company page and adds phone, VAT ID, product keywords, and coordinates, charged as a supplier detail row instead of a supplier row. Default no. |
| `dedupe` | boolean | no | yes (default) returns each company once per run, so a company found by two searches is charged once. no returns it again on each search, charged each time. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find packaging manufacturers in Germany on Europages."
- "List furniture suppliers in Italy with their websites and phone numbers."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `supplier-row`, one supplier from a search page | $0.004 | $0.0038 | $0.0036 | $0.0034 |
| `supplier-detail-row`, one supplier with its company page read | $0.006 | $0.0057 | $0.0054 | $0.0051 |
| `apify-actor-start`, per run start | $0.004 | $0.004 | $0.004 | $0.004 |

Repeats, empty searches, summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-europages-suppliers
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-europages-suppliers
- Publisher: Mamba Labs (mambalabsdev)
