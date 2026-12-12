---
name: email-waterfall-orchestrator-mcp
description: "MCP server for the Mamba Labs Work Email Waterfall actor on Apify. Give it contacts and your own provider API keys and it finds a work email for each, verifies it, and returns real per-provider spend attribution as flat Clay-ready JSON. Use when you want an AI agent to call the Email Waterfall Orchestrator MCP server (find_work_email) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Email Waterfall Orchestrator MCP"
  source: "https://github.com/mambalabsdev/mcp-email-waterfall-orchestrator"
  npm: "@mambalabsdev/mcp-email-waterfall-orchestrator"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Email Waterfall Orchestrator MCP

## What this does

MCP server for the Mamba Labs [Work Email Waterfall](https://apify.com/mambalabs/email-waterfall-orchestrator) actor on Apify.

Give it contacts and your own provider API keys. It finds a work email for each, verifies it, and tells you exactly what each provider cost you.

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
    "mamba-email-waterfall-orchestrator": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-email-waterfall-orchestrator"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_work_email`.

## Inputs

`find_work_email`

Returns one flat row per contact, misses included, plus a summary row carrying the run totals: the address found, which provider found it, its position in the chain, every provider attempted, the verification verdict and its source, and the provider units spent.

## Pricing

Price per event on the Apify FREE plan, from the live pricing record; paid Apify plans pay less per event.

| Event | Price (USD) |
| --- | --- |
| Actor Start (`apify-actor-start`) | 0.00005 |
| Email Search Submitted (`email-search-submitted`) | 0.003 |
| Email Found (`email-found`) | 0.004 |

## Source

- Repository: https://github.com/mambalabsdev/mcp-email-waterfall-orchestrator
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-email-waterfall-orchestrator
- Publisher: Mamba Labs (mambalabsdev)
