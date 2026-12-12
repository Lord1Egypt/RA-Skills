---
name: manufacturer-supplier-finder-mcp
description: "MCP server for Manufacturer and Supplier Finder. Find manufacturers, wholesalers, and distributors for any product in 20 countries, each checked on its own website, with quoted evidence, domain, and a confidence score. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Manufacturer Supplier Finder MCP server (find_suppliers) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Manufacturer Supplier Finder MCP"
  source: "https://github.com/mambalabsdev/mcp-manufacturer-supplier-finder"
  npm: "@mambalabsdev/mcp-manufacturer-supplier-finder"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Manufacturer Supplier Finder MCP

## What this does

Directories, marketplaces, and social networks are never returned. Each candidate site is checked by the Mamba Labs Website Phrase and Business Model Classifier, which the actor runs on your Apify account. When nothing qualifies, one free summary row says how many sites were found and checked. All of the work runs on Apify. This package is a thin client that starts the actor run, waits for it, and hands back the dataset rows.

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
    "mamba-manufacturer-supplier-finder": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-manufacturer-supplier-finder"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_suppliers`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and booleans are sent as strings.

| Input | Type | Description |
|---|---|---|
| `product` | string | What the suppliers make or sell. Required |
| `country` | string | Two letter code, 20 countries. Default US |
| `role` | string | any (default), manufacturer, wholesaler, or distributor |
| `max_results` | string | 1 to 100. Default 20 |
| `require_product_mention` | string | true (default) or false |
| `extra_keywords` | array | Up to 5 extra search words |
| `exclude_domains` | array | Domains never to return |
| `max_charge_usd` | string | Optional cap on the whole run, website checks included |

## Example prompts

- "Find 20 cast iron cookware manufacturers in the United States."
- "Which UK wholesalers sell organic coffee beans? Show me the evidence from their sites."
- "Find private label skin care manufacturers in Germany."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `supplier-found`, per supplier returned | $0.025 | $0.02375 | $0.0225 | $0.02125 |
| `apify-actor-start`, per run start | $0.001 | $0.001 | $0.001 | $0.001 |
| Website check by the classifier (`domain-classified`), per site checked | $0.0045 | $0.004275 | $0.00405 | $0.003825 |
| Classifier start (`apify-actor-start`), per run | $0.0005 | $0.0005 | $0.0005 | $0.0005 |

About 2 sites are checked for each supplier returned. A summary row is free, and a site that cannot be read is not charged.

## Source

- Repository: https://github.com/mambalabsdev/mcp-manufacturer-supplier-finder
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-manufacturer-supplier-finder
- Publisher: Mamba Labs (mambalabsdev)
