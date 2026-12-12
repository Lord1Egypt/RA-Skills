---
name: dailymotion-video-search-mcp
description: "MCP server for Dailymotion Video Search. Videos by keyword, channel, or URL from the public Data API. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Dailymotion Video Search MCP server (search_dailymotion_videos) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Dailymotion Video Search MCP"
  source: "https://github.com/mambalabsdev/mcp-dailymotion-video-search"
  npm: "@mambalabsdev/mcp-dailymotion-video-search"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Dailymotion Video Search MCP

## What this does

Give search terms, channel names, or video URLs. The actor reads Dailymotion's public Data API and returns one row per video: title, description, views, likes, duration, publish date, channel, followers, category, tags, language, country, and links. Each search term is one search; Dailymotion returns at most 1,000 videos per search. Channels list their uploads, newest first by default.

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
    "mamba-dailymotion-video-search": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-dailymotion-video-search"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_dailymotion_videos`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `search_terms` | array | no | Keywords to search Dailymotion for, for example cold email or product demo. Each term is one search. One term per line. In Clay, put the column inside a one item list. |
| `channels` | array | no | Dailymotion channel names or channel URLs, for example bloomberg or https://www.dailymotion.com/bloomberg. Each channel lists its public uploads. |
| `video_urls` | array | no | Dailymotion video URLs or video IDs, for example https://www.dailymotion.com/video/x8j2k2k. Each returns that one video. |
| `sort` | string | no | relevance (default) for searches; recent lists the newest first; visited, visited-week, or visited-month lists the most viewed; trending; old lists the oldest first. Channels use recent when relevance is set. |
| `language` | string | no | Only videos in this language, as a two letter code such as en, fr, or es. Applies to searches. |
| `published_after` | string | no | Only videos published on or after this date, YYYY-MM-DD. |
| `published_before` | string | no | Only videos published before this date, YYYY-MM-DD. |
| `max_videos_per_search` | number | no | At most this many videos per search term, up to 1,000 (Dailymotion's limit per search). Default 100. |
| `max_videos_per_channel` | number | no | At most this many videos per channel, up to 10,000. Default 100. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find the most viewed Dailymotion videos about cold email."
- "List the latest uploads from the Dailymotion channel bloomberg."
- "Get views and likes for these Dailymotion video URLs."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `video-row`, one video | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `apify-actor-start`, per run start | $0.004 | $0.004 | $0.004 | $0.004 |

Searches and channels with no video, unknown video IDs, repeats across queries, rate limits, API errors, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-dailymotion-video-search
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-dailymotion-video-search
- Publisher: Mamba Labs (mambalabsdev)
