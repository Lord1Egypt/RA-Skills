---
name: foundit-jobs-search-mcp
description: "MCP server for Foundit Jobs Search. Jobs in India, Singapore, and Malaysia by keyword and city. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Foundit Jobs Search MCP server (search_foundit_jobs) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Foundit Jobs Search MCP"
  source: "https://github.com/mambalabsdev/mcp-foundit-jobs-search"
  npm: "@mambalabsdev/mcp-foundit-jobs-search"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Foundit Jobs Search MCP

## What this does

Give search terms and optional cities. The actor reads Foundit's public job search and returns one row per job: title, company, location, salary range, experience, skills, industries, functions, posting date, applicants, and links. Each term and city pair is one search. Pick the India, Singapore, or Malaysia site and filter by days since posting.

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
    "mamba-foundit-jobs-search": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-foundit-jobs-search"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_foundit_jobs`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `search_terms` | array | no | Job titles, skills, or keywords to search, for example sales manager or python developer. Each term is one search. One term per line. In Clay, put the column inside a one item list. |
| `locations` | array | no | Optional. Cities or regions, for example Bangalore, Mumbai, or Delhi. Each search term runs once per location. Leave empty to search the whole site. |
| `site` | string | no | Which Foundit site to search: india (foundit.in, default), singapore (foundit.sg), or malaysia (foundit.my). |
| `posted_within_days` | number | no | Optional. Only jobs posted within this many days: 1, 2, 3, 7, 15, 30, or 45. Leave empty for any date. |
| `max_jobs_per_search` | number | no | At most this many jobs per search (each term and location pair), up to 5,000. Default 100. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find sales manager jobs in Bangalore posted in the last 7 days on Foundit."
- "Which companies are hiring python developers in Singapore on Foundit?"
- "List data analyst jobs in Mumbai with salary ranges."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `job-row`, one job | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Searches with no job, repeats across searches in a run, refusals, rate limits, API errors, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-foundit-jobs-search
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-foundit-jobs-search
- Publisher: Mamba Labs (mambalabsdev)
