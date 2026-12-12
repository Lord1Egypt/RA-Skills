---
name: moz-domain-authority-checker-mcp
description: "MCP server for Moz Domain Authority Checker. Bulk Moz DA, PA, and Spam Score on your own Moz API token. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Moz Domain Authority Checker MCP server (get_moz_domain_authority) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Moz Domain Authority Checker MCP"
  source: "https://github.com/mambalabsdev/mcp-moz-domain-authority-checker"
  npm: "@mambalabsdev/mcp-moz-domain-authority-checker"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Moz Domain Authority Checker MCP

## What this does

Give a list of domains or URLs and your own Moz API token. The actor sends them to the official Moz API in groups of 25 and returns one row per target with Domain Authority, Page Authority, Spam Score, linking root domains, link counts, and the date Moz last crawled the page. Each target uses your Moz plan quota.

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
    "mamba-moz-domain-authority-checker": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-moz-domain-authority-checker"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_moz_domain_authority`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `api_key` | string | no | Your own Moz API token from the Moz API dashboard (moz.com/api; a free trial plan exists). It is stored encrypted by Apify, sent only to api.moz.com in the x-moz-token header, and never written to a row or a log. With no token the run writes one free row and reads nothing. |
| `targets` | array | no | Domains or URLs to check, for example moz.com or https://moz.com/blog. Repeats are read once. In Clay, put the column inside a one item list. |
| `scope` | string | no | How Moz reads each target: domain (default; moz.com/blog reads as moz.com), subdomain, subfolder, or url (the exact page). |
| `max_targets` | number | no | Number, default 1000, at most 100000. Targets past this count are not read. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Get the Moz Domain Authority of these 20 domains on my Moz key."
- "Which of these sites has the highest Spam Score?"
- "Compare linking root domains for moz.com and ahrefs.com."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `domain-row`, one domain or URL with Moz metrics | $0.006 | $0.0057 | $0.0054 | $0.0051 |
| `apify-actor-start`, per run start | $0.002 | $0.002 | $0.002 | $0.002 |

A missing or refused token, used up Moz quota, targets Moz has no data for, API errors, and refused input are free. Mamba Labs pays the platform costs of the run. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-moz-domain-authority-checker
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-moz-domain-authority-checker
- Publisher: Mamba Labs (mambalabsdev)
