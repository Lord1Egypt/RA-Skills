---
name: open-tender-rfp-finder-mcp
description: "MCP server for Open Tender and RFP Finder. Find open public tenders and RFPs by keyword, CPV code, and country from UK Contracts Finder, UK Find a Tender, EU TED, and CanadaBuys: one row per notice with buyer, deadline, value, codes, and link. Runs on Api. Use when you want an AI agent to call the Open Tender Rfp Finder MCP server (find_open_tenders) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Open Tender Rfp Finder MCP"
  source: "https://github.com/mambalabsdev/mcp-open-tender-rfp-finder"
  npm: "@mambalabsdev/mcp-open-tender-rfp-finder"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Open Tender Rfp Finder MCP

## What this does

The actor reads UK Contracts Finder, UK Find a Tender, EU TED (Tenders Electronic Daily), and the CanadaBuys open tender file, all official open data with no key. It keeps the notices that match your keywords and filters and returns one flat row per notice: buyer, buyer country, publication day, response deadline, days to deadline, estimated value and currency, CPV or UNSPSC codes, contract type, procedure, the buyer contact email the notice publishes, and a link. Filtered notices are never billed, and when nothing matches one free row says why.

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
    "mamba-open-tender-rfp-finder": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-open-tender-rfp-finder"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_open_tenders`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and booleans are sent as strings.

| Input | Type | Description |
|---|---|---|
| `keywords` | array | Words or phrases to find in the notice title or description, any case. A notice matches any of them. EU TED matches over the full notice text in every language. Empty: every open notice in the window. Up to 25. |
| `exclude_keywords` | array | Drop a notice whose title or description contains any of these. |
| `cpv_prefixes` | array | Keep notices with a CPV code that starts with one of these, for example 72 or 48000000. CanadaBuys uses UNSPSC codes, so a CPV filter leaves it out. |
| `countries` | array | Two letter buyer country codes, for example GB, DE, CA. A portal that covers none of them is skipped. |
| `portals` | array | Portals to read. Default all four. |
| `published_within_days` | string | Publication window in days, 1 to 90, today included. Default 14. |
| `only_open` | string | Drop notices whose deadline has passed. Default true. |
| `min_value` | string | Drop notices valued below this number, in the notice currency. Notices with no value are kept. |
| `max_notices` | string | Notice rows per run, newest first, up to 5000. Each notice row is billed. Default 100. |
| `only_new` | string | Skip notices an earlier run with the same state_key returned. Default false. |
| `state_key` | string | Names the seen list for only_new. |
| `max_charge_usd` | string | Optional. The run stops before any row that would take its charges over this amount. |

## Example prompts

- "Find open UK and Irish public tenders for software published this week."
- "Which German and Dutch public bodies are buying IT services worth more than 100,000 EUR right now?"
- "List open CanadaBuys RFPs for marketing services with their deadlines."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `notice-row`, per notice row | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `apify-actor-start`, per run start | $0.002 | $0.002 | $0.002 | $0.002 |

The no results row and notices skipped by `only_new` are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-open-tender-rfp-finder
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-open-tender-rfp-finder
- Publisher: Mamba Labs (mambalabsdev)
