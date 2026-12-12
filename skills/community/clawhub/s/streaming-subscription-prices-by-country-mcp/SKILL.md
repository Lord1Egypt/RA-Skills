---
name: streaming-subscription-prices-by-country-mcp
description: "MCP server for Streaming Subscription Prices by Country: Spotify and Netflix plan prices per country. Use when you want an AI agent to call the Streaming Subscription Prices By Country MCP server (get_streaming_prices_by_country) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Streaming Subscription Prices By Country MCP"
  source: "https://github.com/mambalabsdev/mcp-streaming-subscription-prices-by-country"
  npm: "@mambalabsdev/mcp-streaming-subscription-prices-by-country"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Streaming Subscription Prices By Country MCP

## What this does

Takes 2 letter country codes and returns Spotify and Netflix monthly plan prices in local currency, one row per plan, with the price text exactly as shown.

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
    "mamba-streaming-subscription-prices-by-country": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-streaming-subscription-prices-by-country"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_streaming_prices_by_country`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `countries` | array | no | 2 letter country codes, such as US, DE, IN, BR, or JP. UK and GB both mean the United Kingdom. Up to 250. Each country is read once per service. |
| `services` | array | no | spotify, netflix, or both. Default both. Spotify rows cost less, because Netflix must be read from an address in each country. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "What does Spotify Premium cost in India, Brazil, and Japan?"
- "Compare Netflix plan prices in the US and Germany."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `plan-row`, one Spotify plan in one country | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `netflix-plan-row`, one Netflix plan in one country | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `country`, one country asked for, served or not | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `apify-actor-start`, per run start | $0.009 | $0.009 | $0.009 | $0.009 |

Country summaries and refused input are free rows. Each country asked for is charged once. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-streaming-subscription-prices-by-country
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-streaming-subscription-prices-by-country
- Publisher: Mamba Labs (mambalabsdev)
