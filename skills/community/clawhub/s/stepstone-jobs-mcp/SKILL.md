---
name: stepstone-jobs-mcp
description: "MCP server for StepStone Jobs: job listings from StepStone in Germany, Austria, Belgium, and the Netherlands. Use when you want an AI agent to call the Stepstone Jobs MCP server (search_stepstone_jobs) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Stepstone Jobs MCP"
  source: "https://github.com/mambalabsdev/mcp-stepstone-jobs"
  npm: "@mambalabsdev/mcp-stepstone-jobs"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Stepstone Jobs MCP

## What this does

Takes job keywords and optional cities and returns one row per StepStone job (up to 25 per search) with title, company, location, salary when shown, posted and expiry dates, and job link.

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
    "mamba-stepstone-jobs": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-stepstone-jobs"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_stepstone_jobs`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `keywords` | array | no | Job titles or skills, for example data engineer, Vertrieb, or sales manager. Each keyword is one StepStone search. From Clay, wrap a column in a one item list. |
| `locations` | array | no | Optional. Cities or regions, for example Berlin, München, Wien, or Amsterdam. Each keyword is searched in each location. Leave empty to search the whole country. |
| `country` | string | no | de (Germany, default), at (Austria), be (Belgium), or nl (Netherlands). |
| `max_jobs_per_search` | number | no | Jobs to return per keyword and location, 1 to 25. The actor reads the first results page of each search, which holds up to 25 jobs. |
| `posted_within_days` | number | no | Optional. Keep only jobs posted in the last N days, 1 to 365. Older jobs are not charged. |
| `include_similar` | boolean | no | yes also returns the similar jobs StepStone shows below the exact matches. Default no: exact matches only. |
| `include_benefits` | boolean | no | yes adds the benefits list StepStone shows on the search page, as plain text. The price is the same either way. Default no. |
| `dedupe` | boolean | no | yes (default) returns a job once per run even when several searches find it. Repeats are not charged. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find data engineer jobs on StepStone in Berlin posted this week."
- "Which companies are hiring sales managers in Vienna on StepStone?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `job-row`, one job | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `search-page`, one search read | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Repeats, older jobs, refused searches, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-stepstone-jobs
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-stepstone-jobs
- Publisher: Mamba Labs (mambalabsdev)
