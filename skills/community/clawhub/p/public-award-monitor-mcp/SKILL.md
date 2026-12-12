---
name: public-award-monitor-mcp
description: "MCP server for the Mamba Labs Government Contract Award Monitor actor on Apify. Pick a public award register and a time window, get back the companies that won public work in it. Use when you want an AI agent to call the Government Contract Award Monitor MCP server (monitor_public_awards) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Government Contract Award Monitor MCP"
  source: "https://github.com/mambalabsdev/mcp-public-award-monitor"
  npm: "@mambalabsdev/mcp-public-award-monitor"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Government Contract Award Monitor MCP

## What this does

MCP server for the Mamba Labs [US and UK Contract Award Winners by Company](https://apify.com/mambalabs/public-award-monitor) actor on Apify.

Pick a register and a time window. It returns the companies that won public work in that window, one flat row per winning company, with award count, total value, awarding body, award date, and a resolved company domain.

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
    "mamba-public-award-monitor": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-public-award-monitor"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `monitor_public_awards`.

## Inputs

### `monitor_public_awards`

Register and window in, the companies that won public work out.

| Input | Type | Required | Notes |
| --- | --- | --- | --- |
| `register` | enum | yes | Which award register to read. `us_federal_contracts` and `us_federal_grants` from USASpending, `us_nih_sbir` from NIH RePORTER, `uk_contracts_finder` and `uk_find_a_tender` from the UK registers. Default `us_federal_contracts`. |
| `window_days` | string | no | How many days back from today to read awards for, 1 to 90. US federal data lags about two days, so do not use a one day window on the US registers. Default `7`. |
| `min_award_value` | string | no | Drops awards below this amount in the register's own currency. Set to 0 to keep everything. Default `100000`. |
| `max_entities` | string | no | Hard cap on billed rows, 1 to 1000. Winners are sorted by total award value, and the run log says how many were dropped. Default `100`. |
| `exclude_government_recipients` | boolean | no | Drops winners that are themselves government, universities, or public authorities. Leave this on for the grant registers or you get state departments of education instead of companies. Default `true`. |
| `resolve_domains` | boolean | no | Looks up each winner's website. Turning it off makes the run roughly 20x faster and returns `recipient_domain` as null with `domain_status` `not_attempted`. Default `true`. |
| `domain_confidence_floor` | enum | no | `strict`, `standard` or `loose`. Strict returns fewer domains and almost no wrong ones. Loose returns the most domains and about a third of them are wrong. Default `standard`. |
| `max_charge_usd` | number | no | Optional spending cap for this call, in USD. The actor stops before any charge that would take the run past this amount and keeps every row already charged. |

## What it does and does not do

It is a thin client for the Apify actor. It passes your input through and returns the actor's output unchanged. Every behavior described above lives in the actor, not here.

This is not a tender feed and not a procurement pipeline tool. It does not tell you what is open to bid on. It reports awards that have already been made and names the company that won.

Errors are surfaced, never swallowed. An invalid input, an invalid token, an exhausted balance, a timeout, or a run that returns anything other than a dataset all come back as an explicit tool error rather than as an empty result.

## Source

- Repository: https://github.com/mambalabsdev/mcp-public-award-monitor
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-public-award-monitor
- Publisher: Mamba Labs (mambalabsdev)
