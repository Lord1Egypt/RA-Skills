---
name: google-play-app-details-mcp
description: "MCP server for Google Play App Details: ratings, installs, price, and developer links for Android apps. Use when you want an AI agent to call the Google Play App Details MCP server (get_google_play_app_details) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Google Play App Details MCP"
  source: "https://github.com/mambalabsdev/mcp-google-play-app-details"
  npm: "@mambalabsdev/mcp-google-play-app-details"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Google Play App Details MCP

## What this does

Takes Android package names, Play URLs, or developer names and returns one row per app with its Google Play details: rating, ratings by star, installs, price, category, developer contact links, and update date.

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
    "mamba-google-play-app-details": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-google-play-app-details"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_google_play_app_details`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `apps` | array | no | Android package names (com.spotify.music) or Google Play app URLs (https://play.google.com/store/apps/details?id=com.spotify.music). |
| `developers` | array | no | Optional. Developer names exactly as an app page shows them (Spotify AB), numeric developer IDs, or developer page URLs. The developer's apps are read in page order. One developer per item; a name may hold commas. |
| `country` | string | no | 2 letter country code for the store (gl), for example US, GB, DE. Prices, currency, and availability follow it. Default US. |
| `language` | string | no | Page language (hl), for example en, de, pt_BR. Descriptions and labels follow it. Default en. |
| `max_apps_per_developer` | number | no | Apps to read from each developer page, in page order. Default 20, maximum 100. |
| `include_description` | boolean | no | true (default) or false. false leaves the long description empty to keep rows small. The price is the same. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Get the Google Play rating, installs, and last update date for com.spotify.music and com.duolingo."
- "List every Google Play app by the developer Spotify AB with its rating and install band."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `app-row`, one app with its details | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.004 | $0.004 | $0.004 | $0.004 |

Developer summaries, missing apps, refused pages, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-google-play-app-details
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-google-play-app-details
- Publisher: Mamba Labs (mambalabsdev)
