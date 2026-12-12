---
name: kleinanzeigen-listings-mcp
description: "MCP server for Kleinanzeigen Listings. Kleinanzeigen.de listings by keyword or search URL, with price and location. Runs on Apify. Use when you want an AI agent to call the Kleinanzeigen Listings MCP server (search_kleinanzeigen_listings) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Kleinanzeigen Listings MCP"
  source: "https://github.com/mambalabsdev/mcp-kleinanzeigen-listings"
  npm: "@mambalabsdev/mcp-kleinanzeigen-listings"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Kleinanzeigen Listings MCP

## What this does

Give search terms or Kleinanzeigen.de search URLs. The actor reads the public search result pages and returns one row per listing: title, description snippet, price, VB flag, old price, postal code, city, area, posted date, shipping and pickup flags, top and wanted ad flags, tags such as mileage, photo count, first photo, and link. The site links 5 result pages per search, so a search returns up to 125 listings plus top ads. Seller names and contact details are not read.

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
    "mamba-kleinanzeigen-listings": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-kleinanzeigen-listings"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_kleinanzeigen_listings`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `search_terms` | array | no | Keywords to search all of Germany for, for example fahrrad or sofa. Each term is one search. One term per line. In Clay, put the column inside a one item list. |
| `search_urls` | array | no | Kleinanzeigen search result URLs copied from your browser after you set a location, radius, category, or price filter, for example https://www.kleinanzeigen.de/s-berlin/sofa/k0l3331. Ad pages are not accepted. |
| `max_listings_per_search` | number | no | At most this many listings per search term or URL, up to 125 (Kleinanzeigen links 5 result pages of 25 per search). Default 50. |
| `include_top_ads` | boolean | no | yes (default) keeps the paid top ads Kleinanzeigen pins to the result pages, flagged is_top_ad; no skips them for free. |
| `include_wanted_ads` | boolean | no | yes (default) keeps requests to buy, flagged is_wanted_ad; no skips them for free. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find used bikes for sale on Kleinanzeigen with prices and postal codes."
- "List the newest sofa listings in Berlin from this Kleinanzeigen search URL."
- "Track VW Golf prices on Kleinanzeigen."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `listing-row`, one listing | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Searches with no listing, repeats across searches, filtered top or wanted ads, refused pages, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-kleinanzeigen-listings
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-kleinanzeigen-listings
- Publisher: Mamba Labs (mambalabsdev)
