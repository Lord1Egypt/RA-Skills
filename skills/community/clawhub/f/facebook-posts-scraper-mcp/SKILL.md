---
name: facebook-posts-scraper-mcp
description: "MCP server for Facebook Posts Scraper: posts from public Facebook Pages as rows. Use when you want an AI agent to call the Facebook Posts Scraper MCP server (get_facebook_page_posts) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Facebook Posts Scraper MCP"
  source: "https://github.com/mambalabsdev/mcp-facebook-posts-scraper"
  npm: "@mambalabsdev/mcp-facebook-posts-scraper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Facebook Posts Scraper MCP

## What this does

Takes public Facebook Page names or addresses and returns one row per post with date, text, reactions, comments, shares, media type, and link.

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
    "mamba-facebook-posts-scraper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-facebook-posts-scraper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_facebook_page_posts`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `pages` | array | no | Public Page names or facebook.com addresses, for example NASA. Groups and personal profiles are not read. In Clay, put the column inside a one item list. |
| `max_posts_per_page` | number | no | Text number from 1 to 500. Default 20. |
| `since_date` | string | no | Optional date like 2026-01-31. Reading stops at the first post older than this. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Get the last 20 posts from the NASA Facebook Page."
- "Get posts since 2026-10-01 from these Facebook Pages."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `post-row`, one post | $0.0075 | $0.007125 | $0.00675 | $0.006375 |
| `apify-actor-start`, per run start | $0.003 | $0.003 | $0.003 | $0.003 |

Page status rows and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-facebook-posts-scraper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-facebook-posts-scraper
- Publisher: Mamba Labs (mambalabsdev)
