---
name: new-company-registrations-feed-mcp
description: "MCP server for New Company Registrations Feed. Find companies newly registered in UK Companies House, Norway Brreg, Finland PRH, and France BODACC, filtered by date, industry code, activity, name, and place: one row per company with number, type, address,. Use when you want an AI agent to call the New Company Registrations Feed MCP server (find_new_company_registrations) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "New Company Registrations Feed MCP"
  source: "https://github.com/mambalabsdev/mcp-new-company-registrations-feed"
  npm: "@mambalabsdev/mcp-new-company-registrations-feed"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# New Company Registrations Feed MCP

## What this does

The actor reads UK Companies House (on your own free Companies House key), Norway Brreg, Finland PRH, and France BODACC company creation notices, keeps the companies registered in your window that match your filters, and returns one flat row per company: register number, name, legal form, registration day, industry codes with their description, activity text, registered address, share capital, and the website and domain when the register lists one. Sole traders are never returned, filtered entries are never billed, and when nothing matches one free row says why.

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
    "mamba-new-company-registrations-feed": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-new-company-registrations-feed"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_new_company_registrations`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and booleans are sent as strings.

| Input | Type | Description |
|---|---|---|
| `registers` | array | Registers to read. Default all four. UK Companies House is read only when the server has COMPANIES_HOUSE_API_KEY set. |
| `registered_within_days` | string | Registration window in days, 1 to 90, today included. Default 7. |
| `industry_codes` | array | Industry code prefixes such as 62, 70.2, or 56. France BODACC has no codes and is skipped when this is set. |
| `activity_keywords` | array | Words in the activity text the register publishes, in its own language, for example logiciel (France) or programvare (Norway). |
| `name_keywords` | array | Words in the company name. |
| `locations` | array | City or region names, or short postal code prefixes such as EC1 or 75. |
| `active_only` | string | Drop entries already marked dissolved, bankrupt, or in liquidation. Default true. |
| `max_companies` | string | Company rows per run, newest first, up to 5000. Each company row is billed. Default 200. |
| `only_new` | string | Skip companies an earlier run with the same state_key returned. Default false. |
| `state_key` | string | Names the seen list for only_new. |
| `max_charge_usd` | string | Optional. The run stops before any row that would take its charges over this amount. |

## Example prompts

- "List IT companies registered in the UK and Norway this week."
- "Which new French companies registered in Paris or Lyon this week do software or IT consulting?"
- "Find new restaurants and cafes registered in Finland and Norway in the last 30 days."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `company-row`, per company row | $0.0035 | $0.003325 | $0.00315 | $0.002975 |
| `apify-actor-start`, per run start | $0.002 | $0.002 | $0.002 | $0.002 |

The no results row and companies skipped by `only_new` are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-new-company-registrations-feed
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-new-company-registrations-feed
- Publisher: Mamba Labs (mambalabsdev)
