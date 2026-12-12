---
name: uk-companies-house-lookup-mcp
description: "MCP server for UK Companies House Lookup: UK company, officer, and filing data from the public register. Use when you want an AI agent to call the Uk Companies House Lookup MCP server (lookup_uk_companies) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Uk Companies House Lookup MCP"
  source: "https://github.com/mambalabsdev/mcp-uk-companies-house-lookup"
  npm: "@mambalabsdev/mcp-uk-companies-house-lookup"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Uk Companies House Lookup MCP

## What this does

Takes Companies House company numbers or company names and returns one row per company with status, type, dates, registered office, SIC codes, and accounts and confirmation statement dates. Officers and filing history add one row per appointment and per filing.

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
    "mamba-uk-companies-house-lookup": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-uk-companies-house-lookup"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `lookup_uk_companies`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `company_numbers` | array | no | Companies House company numbers (for example 00445790 or SC123456) or company page URLs. A number shorter than 8 digits is padded with zeros. In Clay, put the column inside a one item list. |
| `search_terms` | array | no | Company names to search on the register. Each search returns up to the number of companies set below, in Companies House's own order. A name can hold commas. |
| `max_companies_per_search` | number | no | Companies to read for each company name, 1 to 100. Default 5. |
| `name_match` | string | no | words (default): read only companies whose current or previous name holds every word you searched, closest first (legal form words such as LTD are ignored). any: read the register's results in its own order, including companies that share only some words. |
| `include_officers` | boolean | no | true adds one row per officer appointment (directors, secretaries, LLP members), charged per officer. Default false. |
| `current_officers_only` | boolean | no | true returns only officers still in post. Default false, which also returns resigned officers. |
| `max_officers_per_company` | number | no | Most officer rows per company, 1 to 1000. Default 50. |
| `include_filings` | boolean | no | true adds one row per filing history entry, newest first, charged per filing. Default false. |
| `max_filings_per_company` | number | no | Most filing rows per company, 1 to 1000. Default 25. |
| `dedupe` | boolean | no | true (default) reads a company once per run even when two inputs lead to it. The repeat is not charged. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Look up Companies House number 00445790 and list its current directors."
- "Find the UK company called Monzo Bank on Companies House and show its SIC codes and last accounts date."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `company-row`, one company read from the register | $0.004 | $0.0038 | $0.0036 | $0.0034 |
| `officer-row`, one officer appointment | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `filing-row`, one filing history entry | $0.001 | $0.00095 | $0.0009 | $0.00085 |
| `apify-actor-start`, per run start | $0.003 | $0.003 | $0.003 | $0.003 |

Repeats, numbers not found, search summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-uk-companies-house-lookup
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-uk-companies-house-lookup
- Publisher: Mamba Labs (mambalabsdev)
