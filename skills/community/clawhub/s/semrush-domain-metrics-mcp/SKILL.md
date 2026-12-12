---
name: semrush-domain-metrics-mcp
description: "MCP server for Semrush Domain Metrics: public traffic and authority metrics per domain. Use when you want an AI agent to call the Semrush Domain Metrics MCP server (get_semrush_domain_metrics) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Semrush Domain Metrics MCP"
  source: "https://github.com/mambalabsdev/mcp-semrush-domain-metrics"
  npm: "@mambalabsdev/mcp-semrush-domain-metrics"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Semrush Domain Metrics MCP

## What this does

Takes domains and returns one row each with Authority Score, visits, organic and paid traffic, backlinks, rank, competitors, and keywords, from Semrush's public website pages.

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
    "mamba-semrush-domain-metrics": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-semrush-domain-metrics"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_semrush_domain_metrics`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `domains` | array | no | Domains or URLs to look up, such as stripe.com. Semrush publishes a page for some domains only: in a test of 30, 15 had one. |
| `max_domains` | number | no | Text number from 1 to 1000. Default 100. Reads run 20 seconds apart, so 100 domains take about 33 minutes. Set the run timeout to fit. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Get the Semrush Authority Score and monthly visits for stripe.com."
- "Compare backlinks and organic traffic for hubspot.com and notion.so."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `domain-row`, one domain with metrics | $0.01 | $0.0095 | $0.009 | $0.0085 |
| `no-page-row`, one domain with no Semrush page | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `apify-actor-start`, per run start | $0.002 | $0.002 | $0.002 | $0.002 |

Summaries, refused reads, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-semrush-domain-metrics
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-semrush-domain-metrics
- Publisher: Mamba Labs (mambalabsdev)
