---
name: zillow-listing-details-mcp
description: "MCP server for Zillow Listing Details. Zillow home details by URL, ZPID, address, or ZIP code. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Zillow Listing Details MCP server (read_zillow_listings) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Zillow Listing Details MCP"
  source: "https://github.com/mambalabsdev/mcp-zillow-listing-details"
  npm: "@mambalabsdev/mcp-zillow-listing-details"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Zillow Listing Details MCP

## What this does

Give Zillow home URLs, ZPIDs, street addresses, or ZIP codes. You get one flat row per home with price, Zestimate, facts, and status, plus description and the listing agent shown on MLS listings when the home page is read.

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
    "mamba-zillow-listing-details": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-zillow-listing-details"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `read_zillow_listings`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `listings` | array | no | Zillow home URLs, ZPIDs, or street addresses, up to 1,000 per run. An address must include a street number and a city or ZIP code, and it must match the home Zillow returns, or you get a free row. |
| `zip_codes` | array | no | 5 digit US ZIP codes. Each returns the homes on Zillow's search pages for that ZIP code, up to Maximum listings. |
| `listing_status` | string | no | for_sale (default), for_rent, or recently_sold. Used only with ZIP codes. |
| `read_details` | boolean | no | false (default) or true. With false, a ZIP code returns one search row per home at the search row price. With true, the actor reads each home's page at the listing row price, which adds the description and the listing agent. |
| `max_listings` | number | no | The most homes to return in this run, across every input in order, from 1 to 1,000. Default 100. Text or a number. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "What are the price, Zestimate, and listing agent of this Zillow home?"
- "List the homes for sale in ZIP code 78701 with their facts."
- "Which homes recently sold in 60614, and at what price?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `listing-row`, one home page read | $0.006 | $0.0057 | $0.0054 | $0.0051 |
| `search-row`, one home from a ZIP code search | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.007 | $0.007 | $0.007 | $0.007 |

Blocked homes, missing homes, unreadable pages, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-zillow-listing-details
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-zillow-listing-details
- Publisher: Mamba Labs (mambalabsdev)
