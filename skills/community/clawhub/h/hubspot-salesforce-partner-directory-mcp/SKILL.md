---
name: hubspot-salesforce-partner-directory-mcp
description: "MCP server: HubSpot Solutions Partner and Salesforce AppExchange consultant directory search with tier, rating, website, and countries. Use when you want an AI agent to call the Hubspot Salesforce Partner Directory MCP server (search_crm_partner_directories) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Hubspot Salesforce Partner Directory MCP"
  source: "https://github.com/mambalabsdev/mcp-hubspot-salesforce-partner-directory"
  npm: "@mambalabsdev/mcp-hubspot-salesforce-partner-directory"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Hubspot Salesforce Partner Directory MCP

## What this does

Searches the HubSpot Solutions Directory and Salesforce AppExchange consultants and returns one row per partner with tier, rating, website, countries, services, and certifications.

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
    "mamba-hubspot-salesforce-partner-directory": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-hubspot-salesforce-partner-directory"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_crm_partner_directories`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `directories` | array | no | hubspot, salesforce, or both. Empty reads both. |
| `keywords` | array | no | Optional. One search per keyword in each directory, for example migration, CPQ, or a service name. Empty lists the whole directory in the directory's own order. In Clay, wrap a column in a one item list. |
| `hubspot_tiers` | array | no | Optional. HubSpot only: elite, diamond, platinum, gold. Empty returns every tier. |
| `countries` | array | no | Optional. HubSpot only: two letter country codes of the partner's office, for example US, GB, DE. Salesforce AppExchange has no country filter in its list; Salesforce rows carry their countries when details are on. |
| `include_details` | boolean | no | true (default): read each profile for website, countries, regions, industries, services, certifications, and for Salesforce the published company email and phone; charged as a partner detail row. false: list fields only, charged as a partner row. |
| `max_results_per_search` | number | no | Partners returned per directory and keyword, 1 to 5000. Default 50. |
| `dedupe` | boolean | no | true (default): a partner already returned in this run is skipped and not charged. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find HubSpot Elite and Diamond partners in Germany"
- "List Salesforce AppExchange consultants that mention CPQ, with their websites"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `partner-row`, one partner, list fields | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `partner-detail-row`, one partner with its profile | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Search summaries, repeats, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-hubspot-salesforce-partner-directory
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-hubspot-salesforce-partner-directory
- Publisher: Mamba Labs (mambalabsdev)
