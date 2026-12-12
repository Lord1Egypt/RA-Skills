---
name: agent-brokerage-resolver-mcp
description: "MCP server for Agent to Brokerage Resolver. Look up a licensed US real estate agent on the official state register and get the brokerage of record, its active agent count and size band, and license status. 19 states; firm and zip rosters. No emails or pho. Use when you want an AI agent to call the Agent Brokerage Resolver MCP server (resolve_agent_brokerage) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Agent Brokerage Resolver MCP"
  source: "https://github.com/mambalabsdev/mcp-agent-brokerage-resolver"
  npm: "@mambalabsdev/mcp-agent-brokerage-resolver"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Agent Brokerage Resolver MCP

## What this does

Look up a licensed US real estate agent on the official state license register and get the brokerage of record, the brokerage's active agent count and size band (1, 2-15, 16-50, 51+), and the agent's license status and expiry. Covers 19 states; brokerage data in CA, IA, MO, NV, NY, OH, OR, TX, and VT. Three modes: lookup (one agent or a list, by license number or by name), roster_firm (active agents at one brokerage), and roster_zip (brokerage offices in a zip code, NY, MO, OR, and VT). Returns no emails, phone numbers, or home addresses. Ambiguous or unmatched inputs return a free row with row_status explaining why. A run that does not succeed is returned as an error with its run ID.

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
    "mamba-agent-brokerage-resolver": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-agent-brokerage-resolver"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `resolve_agent_brokerage`.

## Inputs

| Input | Type | Required | Description |
|---|---|---|---|
| `mode` | string | no | lookup, roster_firm, or roster_zip. Default lookup. |
| `state` | string | no | Two letter licensing state, for example TX. |
| `license_number` | string | no | Lookup mode. The agent's license number as the register prints it. |
| `agent_name` | string | no | Lookup mode, when there is no license number. First and last name. |
| `brokerage_name` | string | no | Narrows a name match; names the firm in roster_firm mode. |
| `city` | string | no | Narrows a name match by office city or license county. |
| `licenses` | string | no | Lookup batch, one per line: state then license number. |
| `agents` | string | no | Lookup batch, one per line: state, name, brokerage, city, separated by a vertical bar. |
| `brokerage_license_number` | string | no | roster_firm mode. The brokerage's license number. |
| `zip` | string | no | roster_zip mode. A five digit zip code. |
| `zips` | string | no | roster_zip batch, one zip per line. |
| `include_agents` | string | no | roster_zip mode. true also lists each office's active agents. |
| `active_only` | string | no | Roster modes. Active licenses only. Default true. |
| `max_results` | string | no | Roster modes. Rows per brokerage or zip, 1 to 1000. Default 100. |
| `max_charge_usd` | string | no | Optional. The run stops before the row that would take its charges over this amount. |

## Example prompts

- "Which brokerage is Texas agent 134224-SA with, and how big is it?"
- "List the active agents at the brokerage with Texas license 566433-BB."
- "Which real estate brokerages have an office in zip 14201, and how many agents does each have?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `agent-resolved`, per matched lookup row | $0.00195 | $0.001852 | $0.001755 | $0.001657 |
| `roster-row`, per roster row | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.0005 | $0.000475 | $0.00045 | $0.000425 |

Ambiguous, not found, unsupported state, and capped rows are never charged.

## Source

- Repository: https://github.com/mambalabsdev/mcp-agent-brokerage-resolver
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-agent-brokerage-resolver
- Publisher: Mamba Labs (mambalabsdev)
