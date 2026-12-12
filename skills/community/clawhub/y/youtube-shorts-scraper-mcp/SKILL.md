---
name: youtube-shorts-scraper-mcp
description: "MCP server for YouTube Shorts Scraper: Shorts from channels, searches, or links with views, likes, comments, and dates. Use when you want an AI agent to call the Youtube Shorts Scraper MCP server (get_youtube_shorts) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Youtube Shorts Scraper MCP"
  source: "https://github.com/mambalabsdev/mcp-youtube-shorts-scraper"
  npm: "@mambalabsdev/mcp-youtube-shorts-scraper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Youtube Shorts Scraper MCP

## What this does

Takes YouTube channels, search terms, or Short links and returns one row per Short with exact views, likes, comment count, publish date, hashtags, and channel, plus a free report row per source.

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
    "mamba-youtube-shorts-scraper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-youtube-shorts-scraper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_youtube_shorts`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `channels` | array | no | Channel handles (@MrBeast or MrBeast), channel links (https://www.youtube.com/@MrBeast), or UC channel IDs. Each channel's Shorts tab is read. |
| `search_terms` | array | no | Words to search on YouTube with the Shorts filter, one term per line, for example iced coffee recipe. YouTube orders the results. |
| `shorts` | array | no | Single Shorts: links such as https://www.youtube.com/shorts/sHpEqeSByPI, watch links, youtu.be links, or 11 character video IDs. Each one gets a row with its details. |
| `max_shorts_per_source` | number | no | Shorts to return from each channel or search. YouTube shows about 48 a page. Default 30, maximum 1000. |
| `sort` | string | no | Order of a channel's Shorts tab: latest (default), popular (most viewed), or oldest. Searches keep YouTube's own order. |
| `details` | boolean | no | yes (default): read each Short for exact views, likes, comment count, and publish date, priced per Short with details. no: return only what the list shows (ID, title, rounded views, thumbnail) at the lower list price. Short links always get details. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Report rows are always returned. |

## Example prompts

- "Get the 20 most popular YouTube Shorts from @MrBeast with their like and comment counts."
- "Find YouTube Shorts about iced coffee recipes and list the ones with the most views."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `short-detail-row`, one Short with details | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `short-row`, one Short from the list only (details off) | $0.001 | $0.00095 | $0.0009 | $0.00085 |
| `apify-actor-start`, per run start | $0.004 | $0.004 | $0.004 | $0.004 |

Source reports, Shorts YouTube says are not available, refused reads, repeats, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-youtube-shorts-scraper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-youtube-shorts-scraper
- Publisher: Mamba Labs (mambalabsdev)
