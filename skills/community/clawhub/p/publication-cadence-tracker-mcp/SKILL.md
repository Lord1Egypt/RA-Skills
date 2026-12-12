---
name: publication-cadence-tracker-mcp
description: "MCP server for the Mamba Labs Publication Cadence Tracker actor on Apify. Give it a company domain and it returns how much long-form work that company publishes per month and whether the rate is rising or falling, as flat Clay-ready JSON. Use when you want an AI agent to call the Publication Cadence Tracker MCP server (track_publication_cadence) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Publication Cadence Tracker MCP"
  source: "https://github.com/mambalabsdev/mcp-publication-cadence-tracker"
  npm: "@mambalabsdev/mcp-publication-cadence-tracker"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Publication Cadence Tracker MCP

## What this does

MCP server for the Mamba Labs [Publishing Frequency Tracker](https://apify.com/mambalabs/blog-publishing-frequency) actor on Apify.

Give it a company domain. It tells your agent how much long-form work that company publishes per month, and whether that rate is rising or falling.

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
    "mamba-publication-cadence-tracker": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-publication-cadence-tracker"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `track_publication_cadence`.

## Inputs

`track_publication_cadence`

Returns a flat row per domain: `posts_last_30d`, `posts_last_90d`, `posts_last_12m`, `avg_posts_per_month`, `cadence_trend` (`accelerating`, `steady`, `declining`, `dormant`, `unknown`), `trend_pct_change`, `most_recent_post_date`, `days_since_last_post`, `publication_url`, `formats_detected[]`, `distinct_authors_count`, `discovery_method`, `confidence`, and an `evidence[]` array of quotable strings.

## Pricing

You pay per event on Apify, billed to your own Apify account. Prices from the live pricing record, read 2026-10-16:

| Event | Price per event (USD) | Fires when |
| --- | --- | --- |
| `actor-start` | $0.00005 | Charged once when the run starts. |
| `domain-analyzed` | $0.004 on the Free plan, down to $0.0034 on higher Apify plans | Charged once per domain analyzed. Domains with no publication section, and domains whose date field turns out to track edits rather than publication, still count as analyzed and are charged. |

The [actor's Apify page](https://apify.com/mambalabs/blog-publishing-frequency) carries the current prices. Running this server consumes Apify credits.

## Source

- Repository: https://github.com/mambalabsdev/mcp-publication-cadence-tracker
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-publication-cadence-tracker
- Publisher: Mamba Labs (mambalabsdev)
