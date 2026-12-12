---
name: apify-run-health-monitor-mcp
description: "MCP server for Apify Run Health Monitor. Check your own Apify actors for failed, slow, and empty runs on your own token. Runs on Apify. Use when you want an AI agent to call the Apify Run Health Monitor MCP server (check_apify_run_health) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Apify Run Health Monitor MCP"
  source: "https://github.com/mambalabsdev/mcp-apify-run-health-monitor"
  npm: "@mambalabsdev/mcp-apify-run-health-monitor"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Apify Run Health Monitor MCP

## What this does

Give your own Apify API token and the actors to check, or the word all for every actor with a run in the window. The actor reads your run list and the newest datasets from the Apify API and returns one health row per actor: runs by status, failure rate, the latest run, median and slowest duration, slow runs, empty dataset runs, and platform usage, with a verdict and plain reasons. Each failed, timed out, aborted, empty, slow, or stuck run also gets a free alert row with its Console link.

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
    "mamba-apify-run-health-monitor": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-apify-run-health-monitor"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `check_apify_run_health`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `actors` | array | no | Actor IDs, username/name, or Apify Console or Store URLs, one per line. Use the single word all to check every actor that started a run in the window. Store actors you run count too: their runs on your account are read. |
| `api_token` | string | no | Your own Apify API token, from Apify Console, Settings, API and Integrations. It is sent only to api.apify.com and is never stored, logged, or written to a row. A scoped token needs read access to actors, runs, and datasets. With no token, the run writes one free row and reads nothing. |
| `lookback_hours` | number | no | How far back to read runs, 1 to 2160 hours (default 24). Runs started in this window are counted. |
| `max_failure_pct` | number | no | An actor whose failed plus timed out runs pass this share of its finished runs is marked unhealthy, 0 to 100 (default 10). |
| `min_items` | number | no | A succeeded run whose dataset holds fewer items than this counts as empty (default 1). Set 0 to skip the dataset check. |
| `datasets_per_actor` | number | no | How many of each actor's newest succeeded runs get their dataset item count read, 0 to 20 (default 3). |
| `slow_factor` | number | no | A succeeded run that takes more than this many times the actor's median run time, and at least 30 s longer, counts as slow, 1.2 to 100 (default 2). Needs 3 or more succeeded runs in the window. |
| `count_aborted_as_failed` | boolean | no | yes or no (default no). Aborted runs are often stopped by hand, so by default they lower the verdict to warning but do not count in the failure rate. |
| `alert_rows` | boolean | no | yes or no (default yes). Writes a free row for each problem run, newest first, up to 20 per actor. |
| `include_idle_actors` | boolean | no | yes or no (default no). With actors set to all, also checks every actor your account owns that started no run in the window; each gets the verdict no_runs and is charged like any other actor checked. |
| `max_actors` | number | no | Most actors to check in one run, 1 to 1000 (default 100). With all, the actors with the most runs come first. |
| `max_runs` | number | no | Most runs to read from your run list, newest first, 100 to 50000 (default 10000). Each health row says when this limit cut the window short. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Rows already written stay, and one free row names the first actor not checked. |

## Example prompts

- "Check all my Apify actors from the last 24 hours and list the unhealthy ones."
- "Which of my scrapers returned an empty dataset this week?"
- "Show the failed and timed out runs for apify/web-scraper in the last 3 days."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `actor-checked`, one actor checked, with its alert rows | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `apify-actor-start`, per run start | $0.002 | $0.002 | $0.002 | $0.002 |

Alert rows, the row for a missing or refused token, actors not found, and refused input are free. Mamba Labs pays the platform costs of the run. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-apify-run-health-monitor
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-apify-run-health-monitor
- Publisher: Mamba Labs (mambalabsdev)
