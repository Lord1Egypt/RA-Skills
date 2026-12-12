---
name: ticketmaster-event-prices-mcp
description: "MCP server for Ticketmaster Event Prices. Ticketmaster events with price ranges on your own Discovery API key. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Ticketmaster Event Prices MCP server (get_ticketmaster_event_prices) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Ticketmaster Event Prices MCP"
  source: "https://github.com/mambalabsdev/mcp-ticketmaster-event-prices"
  npm: "@mambalabsdev/mcp-ticketmaster-event-prices"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Ticketmaster Event Prices MCP

## What this does

Give search keywords, a city, country, category, or date range, or Ticketmaster event IDs, and your own free Ticketmaster Discovery API key. The actor calls the Discovery API on your key and returns one row per event with date, venue, status, and the price range the API gives (min, max, currency). Price ranges are face value ranges, not seat or resale prices, and some events have none.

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
    "mamba-ticketmaster-event-prices": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-ticketmaster-event-prices"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_ticketmaster_event_prices`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `api_key` | string | no | Your own Consumer Key from developer.ticketmaster.com (free). It is stored encrypted by Apify, sent only to Ticketmaster, and never written to a row or a log. With no key the run writes one free row and reads nothing. |
| `keywords` | array | no | Artist, team, show, or event words. Each keyword runs as its own search with the filters below. Leave empty to search by the filters alone. In Clay, put the column inside a one item list. |
| `event_ids` | array | no | Optional. Ticketmaster Discovery event IDs (for example G5diZfkn0B-bh) to read one by one. These ignore the filters. |
| `country_code` | string | no | Two letter country code, for example US, CA, GB, AU, or DE. Default US. Write any to search every country. |
| `state_code` | string | no | Optional. State or province code, for example NY or ON. |
| `city` | string | no | Optional. City name, for example Chicago. |
| `postal_code` | string | no | Optional. Venue postal code. |
| `classification` | string | no | Optional. A segment, genre, or sub genre name, for example music, sports, rock, or comedy. |
| `start_date` | string | no | Optional. Events on or after this date, YYYY-MM-DD (UTC). |
| `end_date` | string | no | Optional. Events on or before this date, YYYY-MM-DD (UTC). |
| `max_events_per_search` | number | no | Number, default 100, at most 1000. The Discovery API pages no deeper than 1,000 events per search. |
| `only_with_prices` | boolean | no | yes or no (default no). yes skips events the API returns with no price range; skipped events are not charged. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find Coldplay concerts in the US and their price ranges on my Ticketmaster key."
- "List music events in Chicago next month with min and max prices."
- "Get the price range for these Ticketmaster event IDs."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `event-row`, one event row | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `empty-search`, one search or event ID that returned no new event | $0.001 | $0.00095 | $0.0009 | $0.00085 |
| `apify-actor-start`, per run start | $0.002 | $0.002 | $0.002 | $0.002 |

A missing or refused key, a used up daily quota, API errors, and refused input are free. A search with no new event is one empty-search event. Mamba Labs pays the platform costs of the run. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-ticketmaster-event-prices
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-ticketmaster-event-prices
- Publisher: Mamba Labs (mambalabsdev)
