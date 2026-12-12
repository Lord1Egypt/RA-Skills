---
name: xing-jobs-scraper-mcp
description: "MCP server for XING Jobs Scraper: XING job listings by keyword and location. Use when you want an AI agent to call the Xing Jobs Scraper MCP server (search_xing_jobs) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Xing Jobs Scraper MCP"
  source: "https://github.com/mambalabsdev/mcp-xing-jobs-scraper"
  npm: "@mambalabsdev/mcp-xing-jobs-scraper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Xing Jobs Scraper MCP

## What this does

Takes keywords and locations, or XING URLs, and returns one row per job with title, company, city, employment type, salary, apply link, and dates. Job details add posting date, description, career level, discipline, industry, and remote options.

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
    "mamba-xing-jobs-scraper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-xing-jobs-scraper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_xing_jobs`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `keywords` | array | no | Job title, skill, or field, for example python or vertrieb. One search per keyword per location. XING's search is semantic, so it also returns related jobs; the keyword_in_title field marks exact title matches. |
| `locations` | array | no | City names, for example Berlin, München, Wien, or Zürich. XING does not recognize country names or postal codes. Leave empty to search all of XING. |
| `start_urls` | array | no | Optional. XING job search pages (https://www.xing.com/jobs/search?keywords=...) or job pages (https://www.xing.com/jobs/<city>-<title>-<id>). A job page always returns a job detail row. |
| `max_jobs_per_search` | number | no | Jobs to read for each keyword and location, or each search URL. XING lists 20 per page and counts up to 1,000 per search. Default 20, maximum 1000. |
| `include_details` | boolean | no | yes reads each job page and adds posting date, description, postal code, career level, discipline, industry, and remote options, charged as a job detail row instead of a job row. Default no. |
| `dedupe` | boolean | no | yes (default) returns each job once per run, so a job found by two searches is charged once. no returns it again on each search, charged each time. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find Python developer jobs in Berlin on XING."
- "List sales jobs in Munich on XING with salaries and apply links."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `job-row`, one job from a search page | $0.001 | $0.00095 | $0.0009 | $0.00085 |
| `job-detail-row`, one job with its job page read | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Repeats, empty searches, summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-xing-jobs-scraper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-xing-jobs-scraper
- Publisher: Mamba Labs (mambalabsdev)
