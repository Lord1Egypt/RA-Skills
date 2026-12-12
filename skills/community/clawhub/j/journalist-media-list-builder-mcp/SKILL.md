---
name: journalist-media-list-builder-mcp
description: "MCP server for Journalist and Media List Builder. Find journalists who recently wrote about your topics from news bylines: name, outlet, author page, article count, and latest article as proof. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Journalist Media List Builder MCP server (find_journalists) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Journalist Media List Builder MCP"
  source: "https://github.com/mambalabsdev/mcp-journalist-media-list-builder"
  npm: "@mambalabsdev/mcp-journalist-media-list-builder"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Journalist Media List Builder MCP

## What this does

The articles come from the Mamba Labs News and Media Mention Monitor, which the actor runs on your Apify account. Press release wires are left out by default, and agency, desk, and staff bylines are never returned. When no journalist is found, one free summary row gives the article, page, and byline counts. All of the work runs on Apify. This package is a thin client that starts the actor run, waits for it, and hands back the dataset rows.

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
    "mamba-journalist-media-list-builder": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-journalist-media-list-builder"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_journalists`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and yes or no values are sent as strings.

| Input | Type | Description |
|---|---|---|
| `topics` | array | 1 to 20 topics or beats. Required |
| `since_days` | string | Days back, 1 to 90. Default 30 |
| `country` | string | Google News country edition. Default US |
| `language` | string | Language code. Default en |
| `outlets_include` | array | Only these outlet domains |
| `outlets_exclude` | array | Never these outlet domains |
| `include_press_releases` | string | false (default) or true |
| `min_articles` | string | Least matching articles per journalist, 1 to 20. Default 1 |
| `max_articles_per_topic` | string | Newest articles read per topic, 1 to 100. Default 30 |
| `max_journalists` | string | Most journalist rows, 1 to 500. Default 50 |
| `max_charge_usd` | string | Optional cap on the whole run, the news run included |

## Example prompts

- "Which journalists wrote about sales automation in the last month?"
- "Build me a media list of reporters covering fintech funding at TechCrunch and Finextra."
- "Find reporters who wrote at least twice about revenue operations, with their author pages."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `journalist-row`, per journalist and outlet | $0.008 | $0.0076 | $0.0072 | $0.0068 |
| `apify-actor-start`, per run start | $0.0025 | $0.0025 | $0.0025 | $0.0025 |
| News run `article-row`, per article read | $0.0023 | $0.002185 | $0.00207 | $0.001955 |
| News run `apify-actor-start`, per run | $0.0015 | $0.0015 | $0.0015 | $0.0015 |

About half of news article pages name a journalist, so expect roughly 3 to 4 articles per journalist row. A summary row is free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-journalist-media-list-builder
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-journalist-media-list-builder
- Publisher: Mamba Labs (mambalabsdev)
