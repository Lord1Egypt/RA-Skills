---
name: public-company-reporting-window-finder-mcp
description: "MCP server for the Mamba Labs Reporting Window Finder actor on Apify. A domain, ticker, ISIN, LEI or CIK in, and out comes fiscal year end, reporting cadence, the next reporting date, days to event and the open and close of an outreach window. Five tools,. Use when you want an AI agent to call the Reporting Window Finder MCP server (build_company_universe, get_reporting_season, get_reporting_timing, qualify_company, resolve_company) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Reporting Window Finder MCP"
  source: "https://github.com/mambalabsdev/mcp-public-company-reporting-window-finder"
  npm: "@mambalabsdev/mcp-public-company-reporting-window-finder"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Reporting Window Finder MCP

## What this does

MCP server for the Mamba Labs [Reporting Window Finder](https://apify.com/mambalabs/public-company-reporting-window-finder) actor on Apify.

Give it a domain, ticker, ISIN, LEI or CIK and it tells you **when that public company reports**, and when to reach out around it: fiscal year end, reporting cadence, the next reporting date, days to event, and the open and close of an outreach window you define.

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
    "mamba-public-company-reporting-window-finder": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-public-company-reporting-window-finder"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tools: `build_company_universe`, `get_reporting_season`, `get_reporting_timing`, `qualify_company`, `resolve_company`.

## Source

- Repository: https://github.com/mambalabsdev/mcp-public-company-reporting-window-finder
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-public-company-reporting-window-finder
- Publisher: Mamba Labs (mambalabsdev)
