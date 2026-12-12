---
name: news-media-mention-monitor-mcp
description: "MCP server for News and Media Mention Monitor. Watch Google News for companies, brands, people, or topics: one row per article with outlet, date, sentiment, and the publisher URL, only new articles per run. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the News Media Mention Monitor MCP server (monitor_news_mentions) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "News Media Mention Monitor MCP"
  source: "https://github.com/mambalabsdev/mcp-news-media-mention-monitor"
  npm: "@mambalabsdev/mcp-news-media-mention-monitor"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# News Media Mention Monitor MCP

## What this does

Each news.google.com link is resolved to the article's URL on the publisher's site. An article found by two of your search terms comes back once. When a run returns no article, one free summary row says why: nothing matched, everything was returned before, or Google News did not answer. All of the work runs on Apify. This package is a thin client that starts the actor run, waits for it, and hands back the dataset rows.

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
    "mamba-news-media-mention-monitor": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-news-media-mention-monitor"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `monitor_news_mentions`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and yes or no values are sent as strings.

| Input | Type | Description |
|---|---|---|
| `queries` | array | 1 to 50 search terms. Required |
| `exclude_terms` | array | Up to 20 words to leave out |
| `since_days` | string | Days back, 1 to 90. Default 7 |
| `country` | string | Google News country edition. Default US |
| `language` | string | Language code. Default en |
| `resolve_publisher_url` | string | true (default) or false |
| `only_new` | string | true (default) or false |
| `state_key` | string | Name for this watch list |
| `max_articles` | string | Per search term, 1 to 100. Default 50 |
| `max_charge_usd` | string | Optional cap on the run's cost |

## Example prompts

- "What did the news say about Gong and Salesloft this week?"
- "Find news articles about our company from the last 30 days and list the outlets."
- "Any negative headlines about Acme Robotics since my last check?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `article-row`, per article returned | $0.0023 | $0.002185 | $0.00207 | $0.001955 |
| `apify-actor-start`, per run start | $0.0015 | $0.0015 | $0.0015 | $0.0015 |

An article skipped by only_new is not charged. A summary row is free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-news-media-mention-monitor
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-news-media-mention-monitor
- Publisher: Mamba Labs (mambalabsdev)
