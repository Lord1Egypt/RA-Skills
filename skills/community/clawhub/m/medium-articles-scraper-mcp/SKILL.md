---
name: medium-articles-scraper-mcp
description: "MCP server for Medium Articles Scraper: Medium stories by tag, author, or publication with claps and responses. Use when you want an AI agent to call the Medium Articles Scraper MCP server (get_medium_articles) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Medium Articles Scraper MCP"
  source: "https://github.com/mambalabsdev/mcp-medium-articles-scraper"
  npm: "@mambalabsdev/mcp-medium-articles-scraper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Medium Articles Scraper MCP

## What this does

Takes Medium tags, authors, publications, or story links and returns one row per story with title, link, author, publication, publish date, reading time, claps, responses, member-only flag, and tags, optionally the story text, plus a free summary row per source.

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
    "mamba-medium-articles-scraper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-medium-articles-scraper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_medium_articles`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `tags` | array | no | Medium tags such as python or data-engineering, or tag links such as https://medium.com/tag/python. |
| `authors` | array | no | Medium usernames (netflixtechblog or @netflixtechblog) or profile links (https://medium.com/@netflixtechblog, https://name.medium.com). |
| `publications` | array | no | Publication slugs (better-programming), links (https://medium.com/better-programming), or the publication's own domain (netflixtechblog.com). |
| `story_urls` | array | no | Links to single Medium stories, on medium.com or a publication's own domain. The story ID at the end of the link is what is read. |
| `max_stories_per_source` | number | no | Stories to read from each tag, author, or publication. Default 25, maximum 2000. |
| `since_date` | string | no | Optional. A date such as 2026-11-01, or a number of days back such as 7. Older stories are skipped and not charged. |
| `include_text` | boolean | no | yes to add each story's body as plain text, billed as a story with text. Member-only stories return the preview a logged-out reader sees, marked incomplete. Default no. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Get the 50 newest Medium stories tagged python with their claps."
- "Which stories did the Netflix Technology Blog publish on Medium since October 1, and which got the most claps?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `story-row`, one story | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `story-text-row`, one story with its text | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Source summaries, missing names, blocked reads, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-medium-articles-scraper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-medium-articles-scraper
- Publisher: Mamba Labs (mambalabsdev)
