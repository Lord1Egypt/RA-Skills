---
name: google-maps-places-scraper-mcp
description: "MCP server for Google Maps Places Scraper: search Google Maps and get one row per place. Use when you want an AI agent to call the Google Maps Places Scraper MCP server (search_google_maps_places) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Google Maps Places Scraper MCP"
  source: "https://github.com/mambalabsdev/mcp-google-maps-places-scraper"
  npm: "@mambalabsdev/mcp-google-maps-places-scraper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Google Maps Places Scraper MCP

## What this does

Takes searches or known place IDs and returns one row per place with phone, website, address, coordinates, categories, rating, review count, hours, and attributes.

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
    "mamba-google-maps-places-scraper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-google-maps-places-scraper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_google_maps_places`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `search_terms` | array | no | What to search on Google Maps, such as dentist in Austin, TX. One search per entry. Each search returns up to about 120 to 200 places, so split a large area into neighborhoods. |
| `locations` | array | no | Optional. Each search term is run once per location, as "term in location". Leave empty when your searches already name the place. |
| `places` | array | no | Optional. Look up places you already know: a ChIJ place ID, or a Google Maps place URL. Each costs one place row. |
| `max_places_per_search` | number | no | Whole number from 1 to 500. Default 20. Google stops most searches between 120 and 200 places. |
| `only_country` | string | no | Optional 2 letter country code, such as DE. Places in other countries are dropped and not charged. A search for Berlin can otherwise return Berlin, New Jersey, on later pages. |
| `dedupe` | boolean | no | yes or no. Default yes: a place found twice in a run is returned and charged once. |
| `language` | string | no | Language code for names and categories, such as en or de. Default en. |
| `results_country` | string | no | 2 letter code Google uses to tailor results. Default us. It does not limit results to that country; use only_country for that. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find 20 coffee shops in Austin, TX with their phone and website."
- "Look up this Google place ID and give me its hours."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `place-row`, one place | $0.0015 | $0.001425 | $0.00135 | $0.001275 |
| `apify-actor-start`, per run start | $0.007 | $0.007 | $0.007 | $0.007 |

Summaries, repeats, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-google-maps-places-scraper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-google-maps-places-scraper
- Publisher: Mamba Labs (mambalabsdev)
