---
name: naver-blog-search-mcp
description: "MCP server for Naver Blog Search: Naver blog posts for keywords, with date and sort filters. Use when you want an AI agent to call the Naver Blog Search MCP server (search_naver_blogs) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Naver Blog Search MCP"
  source: "https://github.com/mambalabsdev/mcp-naver-blog-search"
  npm: "@mambalabsdev/mcp-naver-blog-search"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Naver Blog Search MCP

## What this does

Takes keywords and returns the Naver blog search results for each, one row per unique post with its URL, title, snippet, blog, and publish date, plus a free summary row per keyword.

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
    "mamba-naver-blog-search": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-naver-blog-search"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_naver_blogs`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `keywords` | array | no | One keyword per item, in Korean or any language, for example 캠핑 or tesla. Up to 200 keywords per run. As text, put one keyword per line. |
| `sort` | string | no | relevance (default): Naver's own order, about 70 to 90 unique posts per keyword before Naver repeats them. newest: newest posts first, up to about 900 per keyword. |
| `period` | string | no | Only posts from this period: all (default), 1d, 1w, 1m, 6m, or 1y. date_from or date_to wins over this. |
| `date_from` | string | no | Optional. Only posts on or after this date, as 2026-01-31. |
| `date_to` | string | no | Optional. Only posts on or before this date, as 2026-01-31. |
| `max_posts_per_keyword` | number | no | Unique posts returned per keyword. Default 100, maximum 900, which is about as deep as Naver's results go. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find the newest Naver blog posts about 캠핑 from the last week."
- "What are Korean bloggers writing about Tesla this month? Give me 60 posts."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `post-row`, one unique blog post | $0.0008 | $0.00076 | $0.00072 | $0.00068 |
| `apify-actor-start`, per run start | $0.006 | $0.006 | $0.006 | $0.006 |

Repeats, sponsored results, keyword summaries, keywords with no post, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-naver-blog-search
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-naver-blog-search
- Publisher: Mamba Labs (mambalabsdev)
