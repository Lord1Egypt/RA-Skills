---
name: ecommerce-store-discovery-mcp
description: "MCP server for Ecommerce Store Discovery. Shopify, WooCommerce, or BigCommerce stores that sell a product, each confirmed on its own homepage, with platform evidence, payments, product count, Tranco rank, and contact links. Runs on Apify. Clay-ready outpu. Use when you want an AI agent to call the Ecommerce Store Discovery MCP server (discover_ecommerce_stores) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Ecommerce Store Discovery MCP"
  source: "https://github.com/mambalabsdev/mcp-ecommerce-store-discovery"
  npm: "@mambalabsdev/mcp-ecommerce-store-discovery"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Ecommerce Store Discovery MCP

## What this does

- Searches Google with each keyword plus a footprint the platform prints on its stores, and drops marketplaces, social networks, and reference sites.
- Reads each candidate's robots.txt and homepage, and returns the store only when the homepage carries the platform's marks, with the evidence and a confidence.
- Per store: payment methods, subscription apps, currencies, Shopify product count, Tranco rank band and trend, contact emails, phone, and Instagram, Facebook, and TikTok links from the homepage.
- Unconfirmed sites are skipped and not charged.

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
    "mamba-ecommerce-store-discovery": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-ecommerce-store-discovery"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `discover_ecommerce_stores`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and booleans are sent as strings.

| Input | Type | Description |
|---|---|---|
| `keywords` | array | What the stores sell. Required |
| `platform` | string | shopify (default), woocommerce, bigcommerce, or any |
| `max_stores` | string | Confirmed stores to return, up to 500. Default 25 |
| `country` | string | Google market. Default US |
| `location_term` | string | Word added to every search |
| `language` | string | Google interface language. Default en |
| `include_product_count` | string | true or false. Default true |
| `include_traffic_rank` | string | true or false. Default true |
| `include_unconfirmed` | string | true or false. Default false |
| `exclude_domains` | array | Domains to skip |
| `max_search_pages` | string | Cap on Google pages read |
| `max_charge_usd` | string | Optional cost cap for the run |

## Example prompts

- "Find 30 Shopify stores that sell coffee beans and show their product counts and contact emails."
- "Which WooCommerce stores in the UK sell dog treats?"
- "List BigCommerce stores selling auto parts, with their payment providers."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `store-found`, one confirmed store | $0.0055 | $0.005225 | $0.00495 | $0.004675 |
| `search-page`, one Google result page read | $0.019 | $0.01805 | $0.0171 | $0.01615 |
| `apify-actor-start`, per run start | $0.002 | $0.002 | $0.002 | $0.002 |

Unconfirmed, refused, and failed sites are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-ecommerce-store-discovery
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-ecommerce-store-discovery
- Publisher: Mamba Labs (mambalabsdev)
