---
name: google-flights-fares-mcp
description: "MCP server for Google Flights Fares: flight prices by route and date from Google Flights. Use when you want an AI agent to call the Google Flights Fares MCP server (get_google_flights_fares) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Google Flights Fares MCP"
  source: "https://github.com/mambalabsdev/mcp-google-flights-fares"
  npm: "@mambalabsdev/mcp-google-flights-fares"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Google Flights Fares MCP

## What this does

Takes routes and travel dates and returns one row per flight option from Google Flights with price, airlines, flight numbers, departure and arrival times, duration, stops, layovers, and emissions.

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
    "mamba-google-flights-fares": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-google-flights-fares"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_google_flights_fares`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `routes` | array | no | One route per line, origin to destination, for example JFK to LAX, JFK-LAX, or New York to London. Airport codes (3 capital letters) give exact airports; a city name lets Google pick the city's airports. From Clay, put the column inside a one item list. |
| `departure_dates` | array | no | One or more outbound dates, YYYY-MM-DD, up to 330 days ahead. Each date is its own search. Empty: 21 days from today. |
| `trip_type` | string | no | round_trip (default) or one_way. A round trip price is the round trip total, and the row lists the outbound flights. |
| `trip_days` | number | no | Round trip only: days between departure and return, 1 to 60. Default 7. Ignored when return_date is set. |
| `return_date` | string | no | Optional. YYYY-MM-DD. Works with one departure date only; for several dates use trip_days. |
| `cabin` | string | no | economy (default), business, or first. Premium economy is not supported. |
| `adults` | number | no | Adult passengers, 1 to 9. Default 1. price_total is for all passengers; price_per_adult divides it. |
| `currency` | string | no | ISO currency code for the prices, for example USD, EUR, GBP. Default USD. |
| `max_flights_per_search` | number | no | 1 to 100. Default 30. The actor reads the flight list Google renders on the search page, usually 6 to 35 options. |
| `nonstop_only` | boolean | no | true: keep only nonstop options; others are left out and not charged. Default false. |
| `dedupe` | boolean | no | true (default): an option already returned for the same route and dates in this run is skipped and not charged. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "What do flights from Boston to Lisbon cost on March 3, returning March 10?"
- "Find nonstop one way fares from SFO to Seattle for the next three Fridays."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `flight-row`, one priced flight option | $0.001 | $0.00095 | $0.0009 | $0.00085 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Options with no price, repeats, rows your filters removed, summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-google-flights-fares
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-google-flights-fares
- Publisher: Mamba Labs (mambalabsdev)
