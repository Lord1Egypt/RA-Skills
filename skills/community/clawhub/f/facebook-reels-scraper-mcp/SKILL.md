---
name: facebook-reels-scraper-mcp
description: "MCP server for Facebook Reels Scraper: reels from public Facebook Pages with plays and engagement. Use when you want an AI agent to call the Facebook Reels Scraper MCP server (get_facebook_page_reels) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Facebook Reels Scraper MCP"
  source: "https://github.com/mambalabsdev/mcp-facebook-reels-scraper"
  npm: "@mambalabsdev/mcp-facebook-reels-scraper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Facebook Reels Scraper MCP

## What this does

Takes public Facebook Page names or addresses and returns one row per reel with plays, reactions, comments, shares, caption, date, length, and link.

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
    "mamba-facebook-reels-scraper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-facebook-reels-scraper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_facebook_page_reels`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `pages` | array | no | Public Page names or facebook.com addresses, for example natgeo or https://www.facebook.com/natgeo/reels/. Groups and personal profiles are not read. In Clay, put the column inside a one item list. |
| `max_reels_per_page` | number | no | Text number from 1 to 300. Default 20. Newest reels first. |
| `since_date` | string | no | Optional date like 2026-01-31. Reading stops at the first reel older than this. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Get the last 20 reels from the National Geographic Facebook Page with their plays."
- "Which of these Facebook Pages' reels since 2026-10-01 got the most plays?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `reel-row`, one reel | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `apify-actor-start`, per run start | $0.007 | $0.007 | $0.007 | $0.007 |

Page status rows and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-facebook-reels-scraper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-facebook-reels-scraper
- Publisher: Mamba Labs (mambalabsdev)
