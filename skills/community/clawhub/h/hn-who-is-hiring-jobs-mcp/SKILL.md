---
name: hn-who-is-hiring-jobs-mcp
description: "MCP server for Hacker News Who Is Hiring Jobs: job posts from the monthly HN hiring threads as rows. Use when you want an AI agent to call the Hn Who Is Hiring Jobs MCP server (search_hn_who_is_hiring) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Hn Who Is Hiring Jobs MCP"
  source: "https://github.com/mambalabsdev/mcp-hn-who-is-hiring-jobs"
  npm: "@mambalabsdev/mcp-hn-who-is-hiring-jobs"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Hn Who Is Hiring Jobs MCP

## What this does

Takes months (or latest) and optional keyword, remote, and visa filters, and returns one row per job post from the Hacker News Who is hiring threads with company, roles, location, salary, tech, and apply link.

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
    "mamba-hn-who-is-hiring-jobs": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-hn-who-is-hiring-jobs"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_hn_who_is_hiring`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `months` | array | no | Thread months to read, for example 2026-11, November 2026, or latest. Leave empty for the latest thread. Up to 24 months a run. From Clay, wrap a column in a one item list. |
| `thread_urls` | array | no | Optional: Who is hiring thread links (https://news.ycombinator.com/item?id=...) or item IDs, read in addition to the months. |
| `keywords` | array | no | Keep only posts whose text holds every word of at least one keyword, for example python, staff engineer, or fintech. Leave empty for every post. |
| `remote_only` | boolean | no | yes keeps only posts whose header says remote. Default no. |
| `visa_sponsorship_only` | boolean | no | yes keeps only posts that mention visa or sponsorship and do not rule it out. Default no. |
| `max_jobs_per_thread` | number | no | Job rows to return per thread, 1 to 2,000. A month's thread holds about 200 to 1,000 job posts. |
| `include_description` | boolean | no | yes (default) adds the full post as plain text. The price is the same either way. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "List remote Python jobs from this month's Hacker News Who is hiring thread."
- "Which companies offering visa sponsorship posted in HN Who is hiring in October?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `job-post`, one job post | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `thread-read`, one thread read | $0.001 | $0.00095 | $0.0009 | $0.00085 |
| `apify-actor-start`, per run start | $0.002 | $0.002 | $0.002 | $0.002 |

Non job comments, filtered posts, repeats, failed threads, and refused input are free; each thread read is 0.001 USD. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-hn-who-is-hiring-jobs
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-hn-who-is-hiring-jobs
- Publisher: Mamba Labs (mambalabsdev)
