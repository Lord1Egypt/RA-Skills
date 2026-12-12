---
name: luma-events-scraper-mcp
description: "MCP server for Luma Events Scraper. Upcoming public lu.ma events by city, category, or organizer calendar. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Luma Events Scraper MCP server (search_luma_events) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Luma Events Scraper MCP"
  source: "https://github.com/mambalabsdev/mcp-luma-events-scraper"
  npm: "@mambalabsdev/mcp-luma-events-scraper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Luma Events Scraper MCP

## What this does

Give Luma cities, categories, organizer calendars, or event links. The actor reads Luma's public event feeds, the same ones luma.com shows a logged out visitor, and returns one row per upcoming event: date, venue, ticket price, guest count, host names, and the organizer's links. Events already returned by an earlier source are skipped free. Attendee lists are never read.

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
    "mamba-luma-events-scraper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-luma-events-scraper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_luma_events`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `cities` | array | no | Luma cities, by the slug or name on luma.com/discover, for example sf, nyc, london, berlin, or San Francisco. Each city is one search of its upcoming events. One per line. In Clay, put the column inside a one item list. |
| `categories` | array | no | Optional. Luma categories to search inside each city: ai, tech, crypto, climate, arts, food, fitness, wellness, books, games, running, family. Each city and category pair is one search. |
| `calendars` | array | no | Luma calendar links or slugs of organizers, communities, or companies, for example https://luma.com/genai-sf. Each calendar returns its upcoming events. |
| `event_urls` | array | no | Luma event links, for example https://luma.com/t7e37p66. Each returns one row with its categories and description. |
| `keywords` | array | no | Optional. Keep only events whose name contains one of these words, for example founders or GTM. Matching ignores case. |
| `days_ahead` | number | no | Only events that start within this many days from now. Default 30, up to 365. |
| `max_events_per_source` | number | no | Stop each city, calendar, or city and category search after this many new events. Default 100, up to 1,000. |
| `include_details` | boolean | no | true reads each event's page data for its categories and description (one more request per event, same price). Default false. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "List AI events in San Francisco in the next two weeks."
- "What events does the luma.com/genai-sf calendar have coming up?"
- "Find paid tech events in New York this month with their organizers' websites."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `event-row`, one event | $0.004 | $0.0038 | $0.0036 | $0.0034 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Sources with no match, unknown cities, calendars, or categories, repeats, rate limits, API errors, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-luma-events-scraper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-luma-events-scraper
- Publisher: Mamba Labs (mambalabsdev)
