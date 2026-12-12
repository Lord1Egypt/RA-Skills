---
name: google-patents-search-mcp
description: "MCP server for Google Patents Search: patents by keyword, assignee, inventor, and date from Google Patents. Use when you want an AI agent to call the Google Patents Search MCP server (search_google_patents) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Google Patents Search MCP"
  source: "https://github.com/mambalabsdev/mcp-google-patents-search"
  npm: "@mambalabsdev/mcp-google-patents-search"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Google Patents Search MCP

## What this does

Takes search terms, an assignee or inventor, filters, or patent numbers and returns one row per patent from Google Patents, with full patent page details when asked.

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
    "mamba-google-patents-search": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-google-patents-search"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_google_patents`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `queries` | array | no | One search per line, as you would type it on patents.google.com, for example solid state battery. A full patents.google.com search link also works and keeps its filters. Clay users: wrap a column in a one item list. |
| `patent_numbers` | array | no | Optional. Publication numbers with the kind code, for example US10000000B2 or EP3000000A1, or patents.google.com/patent links. Each is read from its patent page and returned with full details. |
| `assignee` | string | no | Optional. Company or owner name, for example Waymo. Applies to every search. With no search terms, it is a search on its own. |
| `inventor` | string | no | Optional. Inventor name. Applies to every search. With no search terms, it is a search on its own. |
| `country` | string | no | Optional. Patent office codes, comma separated, for example US,EP,WO. |
| `status` | string | no | Optional. grant for granted patents only, application for applications only. Empty means both. |
| `patent_type` | string | no | Optional. patent (utility) or design. Empty means both. |
| `language` | string | no | Optional. Document language as Google Patents names it, for example ENGLISH or GERMAN. |
| `after_date` | string | no | Optional. Only patents dated on or after this day, YYYY-MM-DD. The date is the one chosen in Date field. |
| `before_date` | string | no | Optional. Only patents dated on or before this day, YYYY-MM-DD. |
| `date_field` | string | no | Which date After and Before use: priority (default), filing, or publication. |
| `sort` | string | no | Empty for relevance, newest, or oldest. |
| `max_results_per_query` | number | no | Most patents returned per search. Default 20, at most 1000 (Google Patents serves 10 pages of 100). |
| `include_details` | boolean | no | true reads each patent's page too: abstract, claims count and first claim, CPC codes, legal status, expiration, citation counts, and legal events. Charged as a detail row instead of a search row. Default false. |
| `dedupe` | boolean | no | true (default) returns each patent once per run, across all searches. Repeats are not charged. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find the 20 newest lidar patents assigned to Waymo."
- "What does patent US10000000B2 claim, and is it still active?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `patent-row`, one patent from a search | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `patent-detail-row`, one patent with full details | $0.007 | $0.00665 | $0.0063 | $0.00595 |
| `apify-actor-start`, per run start | $0.003 | $0.003 | $0.003 | $0.003 |

Repeats, summaries, pages not found, refused pages, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-google-patents-search
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-google-patents-search
- Publisher: Mamba Labs (mambalabsdev)
