---
name: app-store-app-details-mcp
description: "MCP server for App Store App Details: ratings, price, version, and developer links for iOS apps. Use when you want an AI agent to call the App Store App Details MCP server (get_app_store_app_details) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "App Store App Details MCP"
  source: "https://github.com/mambalabsdev/mcp-app-store-app-details"
  npm: "@mambalabsdev/mcp-app-store-app-details"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# App Store App Details MCP

## What this does

Takes App Store IDs, URLs, bundle IDs, developer IDs, or search terms and returns one row per iOS app with its App Store details: rating, ratings count, price, category, version, update date, and developer website.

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
    "mamba-app-store-app-details": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-app-store-app-details"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_app_store_app_details`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `apps` | array | no | App Store IDs (324684580), App Store URLs (https://apps.apple.com/us/app/spotify-music-and-podcasts/id324684580), or bundle IDs (com.spotify.client). |
| `developers` | array | no | Optional. Developer IDs (324684583) or App Store developer page URLs (https://apps.apple.com/us/developer/spotify/id324684583). Names are not accepted; the ID is the number after id in the developer page URL, or developer_id on any app row. |
| `search_terms` | array | no | Optional. Keywords to search the App Store with, for example meditation or budget tracker. One term per item; a term may hold commas. Apps come back in Apple's search order. |
| `country` | string | no | 2 letter country code for the App Store, for example US, GB, DE. Prices, currency, ratings count, and availability follow it. Default US. |
| `max_apps_per_developer` | number | no | Apps to return for each developer. Default 20, maximum 200. |
| `max_results_per_search` | number | no | Apps to return for each search term, in Apple's order. Default 20, maximum 200. |
| `include_description` | boolean | no | true (default) or false. false leaves the long description empty to keep rows small. The price is the same. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Get the App Store rating, ratings count, and last update date for Spotify (324684580) and Instagram (com.burbn.instagram)."
- "Search the US App Store for meditation apps and list the top 20 with rating and price."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `app-row`, one app with its details | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `query`, one answered call to Apple (a developer, a search term, or up to 100 app IDs) | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `apify-actor-start`, per run start | $0.004 | $0.004 | $0.004 | $0.004 |

Missing apps, refused calls, and refused input are free. Each answered call to Apple is one query event on its summary row. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-app-store-app-details
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-app-store-app-details
- Publisher: Mamba Labs (mambalabsdev)
