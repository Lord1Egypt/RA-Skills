---
name: remote-job-boards-feed-mcp
description: "MCP server for Remote Job Boards Feed: remote jobs from Remote OK, Himalayas, and We Work Remotely. Use when you want an AI agent to call the Remote Job Boards Feed MCP server (search_remote_job_boards) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Remote Job Boards Feed MCP"
  source: "https://github.com/mambalabsdev/mcp-remote-job-boards-feed"
  npm: "@mambalabsdev/mcp-remote-job-boards-feed"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Remote Job Boards Feed MCP

## What this does

Takes keywords, or none for the newest jobs, and returns one row per remote job from Remote OK, Himalayas, and We Work Remotely with title, company, location, salary when given, posted date, apply link, and source link.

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
    "mamba-remote-job-boards-feed": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-remote-job-boards-feed"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_remote_job_boards`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `keywords` | array | no | Role or skill keywords, for example sales, devops, or product designer. On Remote OK and We Work Remotely a job matches when every word of the keyword is in its title, company, or the board's tags; Himalayas uses its own search. From Clay, wrap a column in a one item list. |
| `newest_jobs` | boolean | no | yes returns the newest jobs on each board when keywords is empty. Default no. |
| `sources` | array | no | Boards to read: remoteok, himalayas, weworkremotely. Leave empty for all three. |
| `max_jobs_per_source` | number | no | Jobs to return per board and keyword, 1 to 200. Remote OK's feed carries its newest jobs (about 100 per tag), and We Work Remotely's feeds carry their recent jobs per category. |
| `posted_within_days` | number | no | Keep only jobs posted in the last N days, 1 to 365. Leave empty for no limit. Older jobs are not charged. |
| `match_description` | boolean | no | yes also matches a keyword in the job description, which finds more jobs and more loose matches. Default no. |
| `include_description` | boolean | no | yes adds the job description as plain text. The price is the same either way. Default no. |
| `dedupe` | boolean | no | yes (default) returns a job once per run even when several keywords match it. Repeats are not charged. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find remote sales development jobs posted this month."
- "List the newest remote DevOps jobs with salaries."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `job-row`, one job | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Repeats, older jobs, summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-remote-job-boards-feed
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-remote-job-boards-feed
- Publisher: Mamba Labs (mambalabsdev)
