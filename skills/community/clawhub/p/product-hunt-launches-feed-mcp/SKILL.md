---
name: product-hunt-launches-feed-mcp
description: "MCP server for Product Hunt Launches Feed. Daily Product Hunt launches with maker names, website, company domain, X and LinkedIn, votes, and topics. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Product Hunt Launches Feed MCP server (get_product_hunt_launches) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Product Hunt Launches Feed MCP"
  source: "https://github.com/mambalabsdev/mcp-product-hunt-launches-feed"
  npm: "@mambalabsdev/mcp-product-hunt-launches-feed"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Product Hunt Launches Feed MCP

## What this does

The actor reads Product Hunt's public daily launch pages and each launch's product page through the Apify proxy, with robots.txt obeyed. The public daily page shows the day's top featured launches. With your own Product Hunt developer token (`product_hunt_token`), the daily lists come from the official Product Hunt API instead, and `include_unfeatured` adds the launches Product Hunt did not feature. Filter by topic, keyword, or minimum votes, and use `only_new` on a schedule. Each day also returns one free summary row.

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
    "mamba-product-hunt-launches-feed": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-product-hunt-launches-feed"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_product_hunt_launches`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `days_back` | integer | no | The last N full days, Pacific time. Default 1. |
| `dates` | array | no | Specific days as YYYY-MM-DD, up to 31. |
| `include_today` | boolean | no | Also read today's list. Default false. |
| `topics` | array | no | Product Hunt topics by name or slug. |
| `keywords` | array | no | Words to find in the name, tagline, or topics. |
| `min_votes` | integer | no | Minimum votes. Default 0. |
| `max_launches` | integer | no | Launch rows per run. Default 100. |
| `open_product_pages` | boolean | no | Read product pages for website, domain, makers, socials. Default true. |
| `only_new` | boolean | no | Skip launches an earlier run returned. Default false. |
| `state_key` | string | no | Name for the only new launches memory. |
| `product_hunt_token` | string | no | Your own Product Hunt developer token, optional. |
| `include_unfeatured` | boolean | no | With your token, add unfeatured launches. Default false. |
| `max_charge_usd` | string | no | Optional cost cap for the run. |

## Example prompts

- "List yesterday's Product Hunt launches in AI with their company domains and makers."
- "Which developer tools launched on Product Hunt this week with more than 200 votes?"
- "Get the launches of 2026-10-27 into a table."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `launch-row`, per launch delivered | $0.00425 | $0.004038 | $0.003825 | $0.003613 |
| `apify-actor-start`, per run start | $0.002 | $0.002 | $0.002 | $0.002 |

Day summary rows, input refusal rows, launches whose product page could not be read, and launches skipped with only_new are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-product-hunt-launches-feed
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-product-hunt-launches-feed
- Publisher: Mamba Labs (mambalabsdev)
