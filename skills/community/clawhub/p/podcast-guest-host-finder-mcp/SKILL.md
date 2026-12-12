---
name: podcast-guest-host-finder-mcp
description: "MCP server for Podcast Guest and Host Finder. Find podcasts on a topic with the host, the owner email from the public RSS feed, cadence, recent guests, and the contact and be a guest pages. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Podcast Guest Host Finder MCP server (find_podcasts) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Podcast Guest Host Finder MCP"
  source: "https://github.com/mambalabsdev/mcp-podcast-guest-host-finder"
  npm: "@mambalabsdev/mcp-podcast-guest-host-finder"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Podcast Guest Host Finder MCP

## What this does

Each row carries the host, the owner name and email the show publishes in its own RSS feed, episode count and cadence, an active flag, the share of episodes that name a guest, recent guest names (from podcast:person tags or episode titles), companies named beside guests, and the contact and be a guest pages on the show website. Shows come from the Apple Podcasts catalog for a topic, or from the links you give. A show whose feed cannot be read comes back free with Apple catalog fields only.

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
    "mamba-podcast-guest-host-finder": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-podcast-guest-host-finder"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_podcasts`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and booleans are sent as strings.

| Input | Type | Description |
|---|---|---|
| `topic` | string | What the podcasts are about |
| `topics` | array | More topics, up to 20 |
| `podcast_urls` | array | Apple Podcasts links or RSS feed URLs, up to 200 |
| `country` | string | Apple Podcasts catalog country. Default us |
| `max_podcasts` | string | Shows per topic, 1 to 200. Default 25 |
| `episodes_to_read` | string | Newest episodes read per show, 5 to 300. Default 50 |
| `active_within_days` | string | Only shows with an episode in this many days |
| `min_episodes` | string | Only shows with at least this many episodes |
| `guest_shows_only` | string | true or false. Default false |
| `find_contact_page` | string | true or false. Default true |
| `max_charge_usd` | string | Optional cost cap for the run |

## Example prompts

- "Find 25 active B2B sales podcasts that interview guests, with the host email and the be a guest page."
- "Who were the recent guests on these three podcasts, and which companies were they from?"
- "List SaaS marketing podcasts that published in the last 90 days."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `podcast-row`, per show with its feed read | $0.004 | $0.0038 | $0.0036 | $0.0034 |
| `apify-actor-start`, per run start | $0.0005 | $0.0005 | $0.0005 | $0.0005 |

A show whose feed could not be read, no results rows, and error rows are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-podcast-guest-host-finder
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-podcast-guest-host-finder
- Publisher: Mamba Labs (mambalabsdev)
