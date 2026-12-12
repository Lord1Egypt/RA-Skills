---
name: funding-press-signal-scanner-mcp
description: "MCP server for the Mamba Labs Funding & Press Signal Scanner actor on Apify. Scan public news and press sources for a company's funding rounds, exec moves, product launches, and acquisitions by domain, returned as flat Clay-ready event JSON. Use when you want an AI agent to call the Funding & Press Signal Scanner (C1) MCP server (get_funding_press_signals) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Funding & Press Signal Scanner (C1) MCP"
  source: "https://github.com/mambalabsdev/mcp-funding-press-signal-scanner"
  npm: "@mambalabsdev/mcp-funding-press-signal-scanner"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Funding & Press Signal Scanner (C1) MCP

## What this does

This server gives an AI client one tool:

- `get_funding_press_signals`: scan Google News and PR wires for a company's funding rounds, executive moves, product launches, acquisitions, partnerships, and IPOs. Returns deduplicated, dated events in flat, Clay-ready JSON, one row per company, with a per company summary (`has_recent_funding`, `funding_total_estimated`, `latest_event_date`, `most_recent_event_type`) and an `events` array where each event carries its type, date, amount, funding stage, source URL, and a corroborating source count.

All of the work runs on Apify. This package is a thin client that routes the tool call to the actor and hands back the result.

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
    "mamba-funding-press-signal-scanner": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-funding-press-signal-scanner"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_funding_press_signals`.

## Inputs

`get_funding_press_signals`:

- `domain` (string, required): company domain to scan, without https or www, e.g. stripe.com.
- `company_name` (string, optional): company name hint, used when the domain does not match the brand name, e.g. Deel for deel.com.
- `signal_types` (array, optional): report only these event types: `funding_round`, `ipo`, `acquisition`, `exec_move`, `product_launch`, `partnership`. Narrowing narrows the search as well as the answer. Omit for every type.
- `lookback_days` (integer, optional): how far back to search, in days. Default 365.
- `domains` (array, optional): a list of company domains scanned in one run, one row per company. When set and non-empty it overrides `domain` (still required by the schema, so pass the first domain there too).
- `max_charge_usd` (optional): a cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. Omit it to rely on the maximum cost per run set in Apify.

The output is one row per company: `company_domain`, `company_name`, `total_events`, `latest_event_date`, `has_recent_funding`, `funding_total_estimated`, `funding_total_currency`, `most_recent_event_type`, `most_recent_headline`, an `events` array of typed events, a `sources_queried` array, and `run_date`. Each event in the array has `event_type` (funding_round, exec_move, product_launch, acquisition, partnership, ipo), `date`, `headline`, `source_url`, `source_name`, `amount`, `currency`, `funding_stage`, `names`, `description`, and `corroborating_source_count`.

## Example prompts

- "What funding, exec moves, and product launches has stripe.com had recently?"
- "Has ramp.com raised any funding in the last year, and how much?"
- "Scan deel.com (company name Deel) for acquisitions and partnerships."
- "Show me the most recent press events for notion.so as flat JSON."
- "Scan stripe.com, ramp.com, and deel.com for funding rounds in the last 90 days."

## Pricing

Price per event on the Apify FREE plan, from the live pricing record; paid Apify plans pay less per event.

| Event | Price (USD) |
| --- | --- |
| Actor Start (`apify-actor-start`) | 0.00005 |
| result (`apify-default-dataset-item`) | 0.03 |

## Source

- Repository: https://github.com/mambalabsdev/mcp-funding-press-signal-scanner
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-funding-press-signal-scanner
- Publisher: Mamba Labs (mambalabsdev)
