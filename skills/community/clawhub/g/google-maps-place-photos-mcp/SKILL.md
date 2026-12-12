---
name: google-maps-place-photos-mcp
description: "MCP server for Google Maps Place Photos. Place photos with author credits through the official Places API on your own key. Runs on Apify. Use when you want an AI agent to call the Google Maps Place Photos MCP server (get_place_photos) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Google Maps Place Photos MCP"
  source: "https://github.com/mambalabsdev/mcp-google-maps-place-photos"
  npm: "@mambalabsdev/mcp-google-maps-place-photos"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Google Maps Place Photos MCP

## What this does

Give Google Maps places as place IDs, Google Maps URLs, or a business name and city, and your own Google Maps Platform API key. The actor looks each place up with the official Places API (New), takes up to 10 of its photos, and asks Google for a fresh image URL for each at your chosen width. One row per photo carries the URL, the original size, the rank, the author's name and profile link for the attribution Google requires, and the place's name, address, and Google Maps link.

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
    "mamba-google-maps-place-photos": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-google-maps-place-photos"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_place_photos`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `api_key` | string | no | Your own Google API key with Places API (New) enabled and billing turned on for its project. Make one in Google Cloud Console: APIs and Services, Credentials, Create credentials, API key, then enable Places API (New). Google bills your project for each place lookup and each photo URL under its own Maps Platform pricing. The key is stored encrypted by Apify, sent only to places.googleapis.com, and never written to a row or a log. With no key the run writes one free row and reads nothing. |
| `places` | array | no | One place per line: a Google place ID (ChIJ...), a Google Maps URL, or a business name with its city, for example Blue Bottle Coffee, Broadway, Oakland. A name or URL is looked up with Google's text search and the first match is used. Repeats are read once. In Clay, put the column inside a one item list. |
| `max_photos_per_place` | number | no | At most this many photos per place, 1 to 10. Default 10. Google returns at most 10 photos per place. |
| `max_width_px` | number | no | Width of the image URL Google returns, 1 to 4800 pixels. Default 1600. A photo smaller than this comes back at its own size. |
| `resolve_photo_urls` | boolean | no | yes (default) or no. With yes, each photo gets one extra Google call for a fresh image URL. With no, rows carry the photo name, size, and author only, and Google bills only the place lookups. |
| `language` | string | no | Optional. Language for place names and addresses, for example en, de, or pt-BR. Default: Google's choice for the place. |
| `max_places` | number | no | Read at most this many places per run, after repeats are removed. Default 50, up to 1,000. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Get 5 photos of the Ferry Building Marketplace in San Francisco with author credits."
- "Pull the Google Maps photos for these 20 restaurant place IDs so I can review their storefronts."
- "Which of these hotels has the most photos on Google Maps?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `photo-row`, one photo of one place | $0.0015 | $0.001425 | $0.00135 | $0.001275 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

A missing or refused key, a quota stop, a place not found, a place with no photos, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-google-maps-place-photos
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-google-maps-place-photos
- Publisher: Mamba Labs (mambalabsdev)
