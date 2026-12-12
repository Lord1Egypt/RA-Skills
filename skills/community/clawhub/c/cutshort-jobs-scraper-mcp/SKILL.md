---
name: cutshort-jobs-scraper-mcp
description: "MCP server for Cutshort Jobs Scraper: India tech job listings by skill and city. Use when you want an AI agent to call the Cutshort Jobs Scraper MCP server (search_cutshort_jobs) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Cutshort Jobs Scraper MCP"
  source: "https://github.com/mambalabsdev/mcp-cutshort-jobs-scraper"
  npm: "@mambalabsdev/mcp-cutshort-jobs-scraper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Cutshort Jobs Scraper MCP

## What this does

Takes skill or role keywords and Indian cities, or Cutshort URLs, and returns one row per job with title, company, locations, remote type, experience, salary as shown, skills, posted date, and description.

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
    "mamba-cutshort-jobs-scraper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-cutshort-jobs-scraper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_cutshort_jobs`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `keywords` | array | no | Skill or role keywords, for example python, java, devops, or product management. Each keyword is matched to a Cutshort listing page, and the row says which page it used. From Clay, wrap a column in a one item list. |
| `cities` | array | no | Indian cities, for example Bangalore, Mumbai, Delhi, Hyderabad, Pune, or Chennai. Each keyword runs once per city. Leave empty for all of India. |
| `start_urls` | array | no | Cutshort listing pages (https://cutshort.io/jobs/...) or job pages (https://cutshort.io/job/...). |
| `max_jobs_per_search` | number | no | Jobs to return per keyword and city, 1 to 50. A Cutshort listing page shows its newest 50 jobs. |
| `remote_only` | boolean | no | yes keeps only jobs Cutshort labels remote_only or remote_okay. Jobs left out are not charged. |
| `include_description` | boolean | no | yes (default) adds the full job description as plain text. The price is the same either way. |
| `dedupe` | boolean | no | yes (default) returns a job once per run even when several searches list it. Repeats are not charged. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find Python developer jobs in Bangalore on Cutshort."
- "List remote DevOps jobs on Cutshort with salaries and skills."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `job-row`, one job | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Repeats, filtered jobs, empty searches, summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-cutshort-jobs-scraper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-cutshort-jobs-scraper
- Publisher: Mamba Labs (mambalabsdev)
