---
name: google-hotels-prices-mcp
description: "MCP server for Google Hotels Prices: hotel prices by destination and dates from Google Hotels. Use when you want an AI agent to call the Google Hotels Prices MCP server (get_google_hotels_prices) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Google Hotels Prices MCP"
  source: "https://github.com/mambalabsdev/mcp-google-hotels-prices"
  npm: "@mambalabsdev/mcp-google-hotels-prices"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Google Hotels Prices MCP

## What this does

Takes destinations and stay dates and returns one row per property from Google Hotels with nightly price, stay total with taxes and fees, star class, rating, review count, deal label, and amenities.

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
    "mamba-google-hotels-prices": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-google-hotels-prices"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_google_hotels_prices`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `destinations` | array | no | Cities, areas, or landmarks, one per line, for example Miami, Paris 1st arrondissement, or near Times Square. The actor searches "hotels in <destination>". A destination that already says hotels, resorts, hostels, or vacation rentals is sent as written. From Clay, put the column inside a one item list. |
| `check_in` | array | no | One or more check in dates, YYYY-MM-DD, up to 330 days ahead. Each date is its own search. Empty: 14 days from today. |
| `nights` | number | no | Length of each stay, 1 to 30. Default 2. Ignored when check_out is set. |
| `check_out` | string | no | Optional. YYYY-MM-DD. Works with one check in date only; for several dates use nights. |
| `max_hotels_per_search` | number | no | 1 to 40. Default 20. Google Hotels shows about 18 to 20 properties on its first page, and this actor reads that page only. |
| `hotels_only` | boolean | no | true: keep only properties Google gives a star class, and drop vacation rentals and unclassified properties (free). Default false. |
| `priced_only` | boolean | no | true: leave out properties Google shows with no price for your dates. Default false, which returns them as free rows. |
| `dedupe` | boolean | no | true (default): a property already returned for the same dates in this run is skipped and not charged. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "What do hotels in Lisbon cost for March 3 to March 6?"
- "Compare 4-star hotel prices in Miami for the next three weekends."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `property-row`, one priced property | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Properties with no price, repeats, summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-google-hotels-prices
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-google-hotels-prices
- Publisher: Mamba Labs (mambalabsdev)
