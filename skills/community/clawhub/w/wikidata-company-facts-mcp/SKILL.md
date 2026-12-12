---
name: wikidata-company-facts-mcp
description: "MCP server for Wikidata Company Facts: company facts by name, domain, or Wikidata ID. Use when you want an AI agent to call the Wikidata Company Facts MCP server (lookup_wikidata_company_facts) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Wikidata Company Facts MCP"
  source: "https://github.com/mambalabsdev/mcp-wikidata-company-facts"
  npm: "@mambalabsdev/mcp-wikidata-company-facts"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Wikidata Company Facts MCP

## What this does

Takes company names, website domains, or Wikidata IDs and returns one row per company found on Wikidata: legal name, website, founded, headquarters, industry, parent and subsidiaries, founders, CEO, employees, revenue, tickers, and identifiers.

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
    "mamba-wikidata-company-facts": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-wikidata-company-facts"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `lookup_wikidata_company_facts`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `companies` | array | no | Company names to look up, for example Stripe or Siemens. The best company match on Wikidata is returned; items that are not companies (places, people, products) are skipped. One name per line; commas inside a name are kept. In Clay, put the column inside a one item list. |
| `domains` | array | no | Company websites or domains, for example hubspot.com or https://www.siemens.com. Matched against the official website on Wikidata; when no item stores that exact website, the brand word is searched and kept only if its official website is on the same domain. |
| `qids` | array | no | Wikidata item IDs such as Q7624104, or wikidata.org item links. |
| `max_matches_per_name` | number | no | Most companies returned for one company name, 1 to 5. Default 1, the best match. Raise it for a name that several companies share; each company returned is charged. |
| `include_subsidiaries` | boolean | no | true (default) adds subsidiaries: the item's subsidiary statements plus every item that names it as parent organization, up to 50 names. false skips that lookup. |
| `language` | string | no | Language code for names, labels, and the Wikipedia link, for example en, de, fr, or pt-br. Default en. A label missing in that language falls back to English. |
| `dedupe` | boolean | no | true (default) returns each company once per run, even when two inputs find it. A repeat returns a free row with the Wikidata ID. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Rows for inputs with no match are always returned. |

## Example prompts

- "What does Wikidata list as Stripe's headquarters, founders, and parent company?"
- "Give me the ticker, LEI, and employee count for siemens.com."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `company-row`, one company | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.003 | $0.003 | $0.003 | $0.003 |

Inputs with no match, repeats, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-wikidata-company-facts
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-wikidata-company-facts
- Publisher: Mamba Labs (mambalabsdev)
