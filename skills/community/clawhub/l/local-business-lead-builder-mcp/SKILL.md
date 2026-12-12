---
name: local-business-lead-builder-mcp
description: "MCP server for Local Business Lead Builder. Build local business lead lists from Google Maps: one row per business with website, phone, address, coordinates, categories, rating, review count, and hours, for any category and place. Runs on Apify. Clay-read. Use when you want an AI agent to call the Local Business Lead Builder MCP server (build_local_business_leads) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Local Business Lead Builder MCP"
  source: "https://github.com/mambalabsdev/mcp-local-business-lead-builder"
  npm: "@mambalabsdev/mcp-local-business-lead-builder"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Local Business Lead Builder MCP

## What this does

Give `queries` (for example plumber in Austin, TX), or `categories` plus `locations` to search every pair. You get one row per business: name, Google place ID and Maps link, website and domain, phone in local and international format, full address with city, postal code, state, and country, latitude and longitude, categories, star rating, review count, and weekly hours. Each search ends with one free summary row with its counts. Filters for rating, reviews, website, and phone drop businesses before they are billed, and a business found by two searches is returned once. All of the work runs on Apify. This package is a thin client that starts the actor run, waits for it, and hands back the dataset rows.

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
    "mamba-local-business-lead-builder": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-local-business-lead-builder"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `build_local_business_leads`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and booleans are sent as strings.

| Input | Type | Description |
|---|---|---|
| `queries` | array | Searches, for example dentist in Austin, TX. Up to 100 |
| `categories` | array | Business categories, searched in every location |
| `locations` | array | Places: a city with its state or country, a ZIP code, or a neighborhood |
| `max_places_per_query` | string | Place rows per search, 1 to 500. Default 20 |
| `min_rating` | string | Keep businesses rated at or above this |
| `min_reviews` | string | Keep businesses with at least this many reviews |
| `require_website` | string | true or false. Default false |
| `require_phone` | string | true or false. Default false |
| `dedupe` | string | Skip repeats across searches. Default true |
| `language` | string | Two letter language code. Default en |
| `country` | string | Two letter country code for ranking. Default us |
| `max_charge_usd` | string | Optional cost cap for the run |
| `proxy_mode` | string | auto or residential. Default auto |

## Example prompts

- "Find 50 roofing contractors in Denver, CO with a website and at least 4 stars."
- "List dentists in Manchester, UK with their phone numbers and review counts."
- "Build a lead list of HVAC contractors in Austin, Dallas, and Houston, Texas."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `place-row`, per business returned | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `apify-actor-start`, per run start | $0.0005 | $0.0005 | $0.0005 | $0.0005 |

Search summary rows, blocked and error rows, filtered businesses, and skipped repeats are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-local-business-lead-builder
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-local-business-lead-builder
- Publisher: Mamba Labs (mambalabsdev)
