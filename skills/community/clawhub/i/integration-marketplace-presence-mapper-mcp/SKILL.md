---
name: integration-marketplace-presence-mapper-mcp
description: "MCP server for Integration and Marketplace Presence Mapper. Find which app marketplaces list a company: one row per company with its listings on HubSpot, Salesforce AppExchange, Slack, Zapier, Shopify, Atlassian, Chrome Web Store, Microsoft, Google Worksp. Use when you want an AI agent to call the Integration Marketplace Presence Mapper MCP server (get_marketplace_presence) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Integration Marketplace Presence Mapper MCP"
  source: "https://github.com/mambalabsdev/mcp-integration-marketplace-presence-mapper"
  npm: "@mambalabsdev/mcp-integration-marketplace-presence-mapper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Integration Marketplace Presence Mapper MCP

## What this does

Find which app marketplaces list a company. Give a company domain (for example klaviyo.com), optionally its name, or a list of domains. The actor checks HubSpot App Marketplace, Salesforce AppExchange, Slack Marketplace, Zapier, Shopify App Store, Atlassian Marketplace, Chrome Web Store, Microsoft Marketplace, Google Workspace Marketplace, and the WordPress plugin directory. It reads links on the company's own site first, then matches marketplace catalogs by company name and confirms each match on the listing page. Every listing carries a status and a match confidence: 1.0 when the company site links to it, 0.9 when the listing page names the company domain, 0.7 when only the name matches. A company with no listing comes back free with `row_status` `not_listed`.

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
    "mamba-integration-marketplace-presence-mapper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-integration-marketplace-presence-mapper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_marketplace_presence`.

## Inputs

Every buyer facing input of the live actor, unchanged. Omitted inputs take the actor's own defaults. Give one of `company_domain`, `company_name`, or `domains`.

| Input | Type | Required | Description |
|---|---|---|---|
| `company_domain` | string | no | A company website domain, for example klaviyo.com. |
| `company_name` | string | no | The name marketplaces show. Read from the homepage when omitted. |
| `domains` | array | no | Several company domains. Up to 500 per run. |
| `marketplaces` | array | no | hubspot, appexchange, slack, zapier, shopify, atlassian, chrome_web_store, microsoft, google_workspace, wordpress. Omit for all ten. |
| `max_charge_usd` | string | no | Optional cost cap for the run. |
| `skipCache` | string | no | true checks again instead of the free 7 day cache. Default false. |
| `proxy_mode` | string | no | auto, direct, or residential. Default auto. |

## Example prompts

- "Which app marketplaces list klaviyo.com?"
- "For gong.io, outreach.io, and pandadoc.com, who is on the HubSpot and Salesforce marketplaces?"
- "Does docusign.com have a Chrome extension or a Google Workspace add-on, and how many users?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `listing-found`, per marketplace listing found | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.002 | $0.002 | $0.002 | $0.002 |

A company listed on 4 marketplaces is 4 events. Companies with no listing, blocked or skipped marketplaces, and cached rows are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-integration-marketplace-presence-mapper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-integration-marketplace-presence-mapper
- Publisher: Mamba Labs (mambalabsdev)
