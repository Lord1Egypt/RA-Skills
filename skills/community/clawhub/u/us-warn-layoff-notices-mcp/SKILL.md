---
name: us-warn-layoff-notices-mcp
description: "MCP server for US WARN Layoff Notices: state WARN layoff and closure notices as rows. Use when you want an AI agent to call the Us Warn Layoff Notices MCP server (search_warn_layoff_notices) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Us Warn Layoff Notices MCP"
  source: "https://github.com/mambalabsdev/mcp-us-warn-layoff-notices"
  npm: "@mambalabsdev/mcp-us-warn-layoff-notices"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Us Warn Layoff Notices MCP

## What this does

Takes states, a date window, and optional company and size filters, and returns one row per WARN layoff or closure notice with company, location, employees affected, notice date, effective date, layoff type, and the state's source link.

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
    "mamba-us-warn-layoff-notices": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-us-warn-layoff-notices"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_warn_layoff_notices`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `states` | array | no | Two letter state codes or state names: CA, CO, MD, TX, WA, or all for every covered state. A state outside this list refuses the input with a note, at no charge. |
| `notice_within_days` | number | no | Keep notices dated in the last N days, 1 to 3650. The date is the notice date, or the date the state received it where the state publishes no notice date (Washington). Leave empty for every notice the source holds. Older notices are not charged. |
| `notice_date_from` | string | no | Optional. A date as YYYY-MM-DD. When set it replaces notice_within_days. |
| `companies` | array | no | Optional. Keep only notices whose company name contains one of these words, for example Amazon or Starbucks. Case does not matter. From Clay, wrap a column in a one item list. |
| `min_employees` | number | no | Optional. Keep only notices that name at least this many affected employees in the state. Default 0 (every notice). |
| `max_notices_per_state` | number | no | Notices to return per state, newest first, 1 to 5000. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "List WARN layoff notices filed in California and Washington this month."
- "Find WARN notices from Amazon or Starbucks in the last 90 days."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `notice-row`, one notice | $0.0025 | $0.002375 | $0.00225 | $0.002125 |
| `apify-actor-start`, per run start | $0.01 | $0.01 | $0.01 | $0.01 |

Repeats, notices outside your filters, state summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-us-warn-layoff-notices
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-us-warn-layoff-notices
- Publisher: Mamba Labs (mambalabsdev)
