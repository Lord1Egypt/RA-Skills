---
name: tiktok-video-stats-mcp
description: "MCP server for TikTok Video Stats. Plays, likes, comments, shares, and saves for TikTok posts by URL. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Tiktok Video Stats MCP server (get_tiktok_video_stats) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Tiktok Video Stats MCP"
  source: "https://github.com/mambalabsdev/mcp-tiktok-video-stats"
  npm: "@mambalabsdev/mcp-tiktok-video-stats"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Tiktok Video Stats MCP

## What this does

Give TikTok video or photo post URLs or post IDs. You get one flat row per post with plays, likes, comments, shares, saves, caption, hashtags, post date, sound, and the author's public follower and like totals.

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
    "mamba-tiktok-video-stats": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-tiktok-video-stats"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_tiktok_video_stats`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `videos` | array | no | TikTok video or photo post URLs (https://www.tiktok.com/@handle/video/ID) or numeric post IDs, up to 1,000 per run. Duplicates are read once. |
| `max_videos` | number | no | The most posts to read in this run, from 1 to 1,000. Default 100. Text or a number. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "How many plays, likes, and shares does this TikTok video have?"
- "Compare the engagement on these 5 TikTok posts."
- "When was this TikTok posted, and what hashtags does it use?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `video-row`, one post read | $0.0004 | $0.00038 | $0.00036 | $0.00034 |
| `missing-post`, one post TikTok reports as deleted, private, or missing | $0.0004 | $0.00038 | $0.00036 | $0.00034 |
| `apify-actor-start`, per run start | $0.006 | $0.006 | $0.006 | $0.006 |

TikTok bot check pages, values that are not TikTok posts, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-tiktok-video-stats
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-tiktok-video-stats
- Publisher: Mamba Labs (mambalabsdev)
