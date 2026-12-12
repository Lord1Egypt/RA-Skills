---
name: court-docket-monitor-mcp
description: "MCP server for Court Docket Monitor. US federal court dockets by party name or docket number on your own CourtListener token. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Court Docket Monitor MCP server (search_court_dockets) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Court Docket Monitor MCP"
  source: "https://github.com/mambalabsdev/mcp-court-docket-monitor"
  npm: "@mambalabsdev/mcp-court-docket-monitor"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Court Docket Monitor MCP

## What this does

Give company or person names, or docket numbers, and your own free CourtListener API token. The actor searches the CourtListener RECAP Archive of US federal dockets with the official API and returns one row per docket: case name, docket number, court, date filed, open or terminated, nature of suit, cause, judge, parties, attorneys, and firms. Filter by court and filing date. Requests go 12.5 s apart to stay inside CourtListener's default token limits.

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
    "mamba-court-docket-monitor": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-court-docket-monitor"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_court_dockets`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `api_token` | string | no | Your own CourtListener API token, 40 letters and digits, from courtlistener.com/profile/api/ (a free account). It is stored encrypted by Apify, sent only to courtlistener.com, and never written to a row or a log. With no token the run writes one free row and reads nothing. |
| `parties` | array | no | Company or person names to find as a party on federal dockets, for example Tesla, Inc. One name per line. Repeats are searched once. In Clay, put the column inside a one item list. |
| `docket_numbers` | array | no | Docket numbers to look up, for example 1:24-cv-01234. Add a court in courts to narrow a number that more than one court uses. |
| `courts` | array | no | CourtListener court IDs to search, for example nysd, cand, ded, or ca9. Leave empty for every federal court. The list is at courtlistener.com/help/api/jurisdictions/. |
| `filed_in_last_days` | number | no | Only dockets filed in the last N days, for example 30. Empty or 0 for any date. When filed_after is also set, the later date wins. |
| `filed_after` | string | no | Only dockets filed on or after this date, YYYY-MM-DD. |
| `filed_before` | string | no | Only dockets filed on or before this date, YYYY-MM-DD. |
| `order` | string | no | newest (default) lists the latest filed dockets first, oldest the earliest, relevance by CourtListener's search score. |
| `exact_party` | boolean | no | yes (default) or no. With yes, a docket is returned and charged only when one of its parties holds every word of your name, in order; looser search hits are skipped free. With no, every docket CourtListener returns is kept. |
| `max_dockets_per_search` | number | no | Stop each name or number after this many docket rows. Default 50, at most 2000. |
| `max_requests` | number | no | Most CourtListener API calls this run makes. Default 40. A free CourtListener token allows 5 a minute, 50 an hour, and 125 a day; each call returns one page of dockets. Searches not reached get a free row. |
| `max_charge_usd` | string | no | Stop the run before its charges pass this amount in USD. Empty for no cap beyond the one set in Apify. |

## Example prompts

- "Find federal lawsuits filed against Tesla in the last 90 days."
- "List dockets in the Southern District of New York where Goldman Sachs is a party since 2025."
- "Look up docket 1:24-cv-01234 in nysd."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `docket-row`, one federal docket | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `apify-actor-start`, per run start | $0.006 | $0.006 | $0.006 | $0.006 |

A missing or refused token, a rate limit, searches with no match, API errors, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-court-docket-monitor
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-court-docket-monitor
- Publisher: Mamba Labs (mambalabsdev)
