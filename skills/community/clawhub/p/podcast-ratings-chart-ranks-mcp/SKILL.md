---
name: podcast-ratings-chart-ranks-mcp
description: "MCP server for Podcast Ratings and Chart Ranks: Apple Podcasts ratings, rating counts, episode cadence, and chart ranks per show. Use when you want an AI agent to call the Podcast Ratings Chart Ranks MCP server (get_podcast_ratings_chart_ranks) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Podcast Ratings Chart Ranks MCP"
  source: "https://github.com/mambalabsdev/mcp-podcast-ratings-chart-ranks"
  npm: "@mambalabsdev/mcp-podcast-ratings-chart-ranks"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Podcast Ratings Chart Ranks MCP

## What this does

Takes Apple Podcasts URLs, IDs, RSS feed URLs, or show names and returns one row per show with the Apple star rating, rating count, star split, episode count, update frequency, days since the last episode, and Top Podcasts chart ranks by country and genre.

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
    "mamba-podcast-ratings-chart-ranks": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-podcast-ratings-chart-ranks"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_podcast_ratings_chart_ranks`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `podcasts` | array | no | One per line: an Apple Podcasts URL, an Apple Podcasts ID (for example 1469759170), an RSS feed URL, or a show name. A name is matched to Apple's search: an exact name match first, else the top hit, and match_type says which. From Clay, put the column inside a one item list. |
| `country` | string | no | Two letter country code of the Apple Podcasts store to read the show pages and ratings in. Ratings are per store. Default us. |
| `chart_countries` | array | no | Two letter country codes whose Top Podcasts charts to check, up to 10. Empty: the store country only. |
| `genre_charts` | boolean | no | true (default): also check the Top Podcasts chart of each genre the show is listed in, not only the overall chart. |
| `max_genre_charts` | number | no | 0 to 100. Default 30. Each chart country and genre pair is one chart read; this caps how many genre charts a run reads. |
| `dedupe` | boolean | no | true (default): a show already returned in this run is left out and not charged. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. |

## Example prompts

- "How many Apple ratings does the Huberman Lab podcast have, and where does it rank?"
- "Rank these 20 business podcasts by Apple rating count and tell me which publish weekly."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `show-row`, one podcast with data | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Shows not found, repeats, refused pages, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-podcast-ratings-chart-ranks
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-podcast-ratings-chart-ranks
- Publisher: Mamba Labs (mambalabsdev)
