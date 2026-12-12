---
name: brazil-cnpj-company-data-mcp
description: "MCP server for Brazil CNPJ Company Data: Brazilian company and partner data from the Receita Federal open data. Use when you want an AI agent to call the Brazil Cnpj Company Data MCP server (lookup_brazil_cnpj) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Brazil Cnpj Company Data MCP"
  source: "https://github.com/mambalabsdev/mcp-brazil-cnpj-company-data"
  npm: "@mambalabsdev/mcp-brazil-cnpj-company-data"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Brazil Cnpj Company Data MCP

## What this does

Takes CNPJs and returns one row per company with status, size, capital, CNAE activities, address, phones, Simples and MEI, and tax regime. Partners add one row per partner or administrator.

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
    "mamba-brazil-cnpj-company-data": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-brazil-cnpj-company-data"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `lookup_brazil_cnpj`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `cnpjs` | array | no | CNPJs to look up, 14 digits with or without punctuation (07.526.557/0001-00 or 07526557000100). An 8 digit root reads the head office. Up to 10,000 per run. In Clay, put the column inside a one item list. |
| `include_partners` | boolean | no | true adds one row per partner or administrator (QSA), charged per partner. Default false. |
| `max_partners_per_company` | number | no | Most partner rows per company, 1 to 1000. Default 100. |
| `dedupe` | boolean | no | true (default) reads a CNPJ once per run even when it appears twice. The repeat is not charged. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Look up CNPJ 07.526.557/0001-00 and list its partners."
- "Is the Brazilian company with CNPJ 33000167000101 active, and what is its main activity?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `company-row`, one company read from the CNPJ registry | $0.0035 | $0.003325 | $0.00315 | $0.002975 |
| `partner-row`, one partner (QSA) of a company | $0.001 | $0.00095 | $0.0009 | $0.00085 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Repeats, CNPJs not found, invalid values, summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-brazil-cnpj-company-data
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-brazil-cnpj-company-data
- Publisher: Mamba Labs (mambalabsdev)
