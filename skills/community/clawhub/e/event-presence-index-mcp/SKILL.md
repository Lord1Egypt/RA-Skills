---
name: event-presence-index-mcp
description: "MCP server for the Mamba Labs Event Presence Index actor on Apify. Company domain in, the third party conferences and trade shows that company publicly says it attends out, with a year for each. Use when you want an AI agent to call the Event Presence Index MCP server (map_company_event_presence) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Event Presence Index MCP"
  source: "https://github.com/mambalabsdev/mcp-event-presence-index"
  npm: "@mambalabsdev/mcp-event-presence-index"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Event Presence Index MCP

## What this does

MCP server for the Mamba Labs [Event Presence Index](https://apify.com/mambalabs/event-presence-index) actor on Apify.

Give it a company domain. It returns the third party conferences and trade shows that company publicly says it attends, with a year for each where one can be resolved, as one flat row. Its own conference is reported separately and never mixed into the attendance list.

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
    "mamba-event-presence-index": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-event-presence-index"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `map_company_event_presence`.

## Inputs

### `map_company_event_presence`

Company domain in, the events that company says it attends out.

| Input | Type | Required | Notes |
| --- | --- | --- | --- |
| `domain` | string | no | A single company domain, for example 6sense.com. Protocol and path are stripped. |
| `domains` | array | no | A list of company domains, one row per domain in one run. Use this or Domain; when both are set, this list wins. Each domain is billed as its own row. |
| `company_name` | string | no | Improves matching when the brand differs from the domain stem, for example Gong for gong.io. Derived from the domain when left empty. |
| `years` | string | no | Comma separated, for example 2025,2026. Events dated outside this set are still returned and flagged. Sent as a string so it works from Clay. Default `2025,2026`. |
| `include_own_events` | boolean | no | Reports whether the company runs its own conference as a separate field. It is never mixed into the attendance list. Default `true`. |
| `max_queries` | enum | no | `1` to `5`. 2 is the measured sweet spot: search engines refuse a third query from the same container almost every time. Sent as a string so it works from Clay. Default `2`. |
| `skipCache` | enum | no | `false` uses the 21 day result cache, `true` forces a fresh look. Default `false`. |
| `max_charge_usd` | number | no | Optional cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. Omit to rely on the maximum cost per run set in Apify. |

## What it does and does not do

It is a thin client for the Apify actor. It passes your input through and returns the actor's output unchanged. Every behavior described above lives in the actor, not here.

This is not an events database. It is not a ticketing feed, not a directory of conferences, and not a list of everyone exhibiting at a show. It takes a company and reports what that company publishes about the events it attends.

Errors are surfaced, never swallowed. An invalid input, an invalid token, an exhausted balance, a timeout, or a run that returns anything other than a dataset all come back as an explicit tool error rather than as an empty result.

## Source

- Repository: https://github.com/mambalabsdev/mcp-event-presence-index
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-event-presence-index
- Publisher: Mamba Labs (mambalabsdev)
