---
name: india-mca-company-data-mcp
description: "MCP server for India MCA Company Data: Indian company and LLP master data and directors by CIN, LLPIN, or name. Use when you want an AI agent to call the India Mca Company Data MCP server (get_india_company_data) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "India Mca Company Data MCP"
  source: "https://github.com/mambalabsdev/mcp-india-mca-company-data"
  npm: "@mambalabsdev/mcp-india-mca-company-data"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# India Mca Company Data MCP

## What this does

Takes CINs, LLPINs, ZaubaCorp URLs, or company names and returns one row per Indian company or LLP with MCA status, ROC, category, class, incorporation date, capital, registered address, registered email, other names, and current directors with DIN and appointment date.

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
    "mamba-india-mca-company-data": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-india-mca-company-data"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_india_company_data`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `companies` | array | no | One entry per company: a CIN (L85110KA1981PLC013115), an LLPIN (AAA-1234), a ZaubaCorp company URL, or a company name. A name is searched on ZaubaCorp and the top matches are read. From Clay, put the column inside a one item list. |
| `name_matches` | number | no | For a company name: how many search results to read, from 1 (default) to 10. Each company read is one company row. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Look up the directors and paid-up capital of CIN L85110KA1981PLC013115."
- "Find the MCA record for Razorpay Software and list its current directors."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `company-row`, one company read | $0.006 | $0.0057 | $0.0054 | $0.0051 |
| `apify-actor-start`, per run start | $0.004 | $0.004 | $0.004 | $0.004 |

Repeats, missing companies, blocked pages, search summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-india-mca-company-data
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-india-mca-company-data
- Publisher: Mamba Labs (mambalabsdev)
