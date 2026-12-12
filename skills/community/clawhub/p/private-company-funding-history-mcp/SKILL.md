---
name: private-company-funding-history-mcp
description: "MCP server for Private Company Funding History. Every SEC Form D and Form C funding round a private US company filed, from EDGAR. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Private Company Funding History MCP server (get_company_funding_history) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Private Company Funding History MCP"
  source: "https://github.com/mambalabsdev/mcp-private-company-funding-history"
  npm: "@mambalabsdev/mcp-private-company-funding-history"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Private Company Funding History MCP

## What this does

Give company legal names or SEC CIKs. For each company the actor finds its SEC entity, lists every Form D (private placement) and Form C (crowdfunding) offering it filed, and reads the latest document of each. You get one company row with totals and dates, and one row per offering with amounts offered and sold, the first sale date, security types, investor count, executives, the crowdfunding platform for Form C, and a link to the filing.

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
    "mamba-private-company-funding-history": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-private-company-funding-history"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_company_funding_history`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `companies` | array | no | One company per item: its legal name as filed with the SEC (Ramp Business Corp, Commure, Inc.) or its SEC CIK (1803782). Legal suffixes such as Inc or LLC can be left off. As text, put one company per line; commas inside a name are kept. |
| `match` | string | no | exact (default): the EDGAR name must equal your name once legal suffixes are removed. starts_with: if there is no exact match, take the most viewed EDGAR name that starts with your name and is not a fund, SPV, or series. Check entity_name on the row. |
| `forms` | string | no | both (default): Form D private placements and Form C crowdfunding offerings. d: Form D only. c: Form C only. |
| `filed_after` | string | no | Optional. Keep offerings with a filing on or after this date, as YYYY-MM-DD or a year such as 2022. |
| `max_rounds_per_company` | number | no | Newest offerings first, 1 to 200. Default 50. The company row counts every offering on file. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Rows already charged are kept. |

## Example prompts

- "What has Ramp Business Corp raised according to its SEC filings?"
- "List every Form D funding round Notion Labs filed."
- "Which crowdfunding platform did FERRA Kitchen use, and what was its target?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `company-history`, one company with funding filings found, company row plus its first 25 round rows | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `extra-rounds`, each further block of up to 25 round rows for one company | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `lookup-no-funding`, one name or CIK looked up with no SEC match or no funding filings | $0.001 | $0.00095 | $0.0009 | $0.00085 |
| `apify-actor-start`, per run start | $0.0012 | $0.0012 | $0.0012 | $0.0012 |

A refused input and a refused SEC read are free. A name with no match or no funding filings is one 0.001 USD lookup. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-private-company-funding-history
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-private-company-funding-history
- Publisher: Mamba Labs (mambalabsdev)
