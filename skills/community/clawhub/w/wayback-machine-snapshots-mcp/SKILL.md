---
name: wayback-machine-snapshots-mcp
description: "MCP server for Wayback Machine Snapshots: capture history, changes, and archived page text for any URL or domain. Use when you want an AI agent to call the Wayback Machine Snapshots MCP server (list_wayback_snapshots) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Wayback Machine Snapshots MCP"
  source: "https://github.com/mambalabsdev/mcp-wayback-machine-snapshots"
  npm: "@mambalabsdev/mcp-wayback-machine-snapshots"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Wayback Machine Snapshots MCP

## What this does

Takes web addresses or domains and returns one row per Wayback Machine capture from the archive's capture index, with the archived page text when asked.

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
    "mamba-wayback-machine-snapshots": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-wayback-machine-snapshots"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `list_wayback_snapshots`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `urls` | array | no | Web addresses (https://stripe.com/pricing) or domains (stripe.com). Up to 10,000 captures each. Clay: put the column inside a one item list. |
| `match_type` | string | no | exact (default): this one address. prefix: every address that starts with it, for example stripe.com/docs. host: every address on this host. domain: this host and every subdomain. Host and domain searches of very large sites can time out in the archive's index. |
| `date_from` | string | no | Optional. Earliest capture, as a year, month, or date: 2019, 2019-06, or 2019-06-15. |
| `date_to` | string | no | Optional. Latest capture, as a year, month, or date. |
| `closest_to` | string | no | Optional. Return the captures nearest this year, month, or date instead of a date range, nearest first. With this set, Max snapshots per address defaults to 1, From and To are not used, and with Read page text only HTTP 200 captures are kept. |
| `collapse` | string | no | none (default): every capture. day, month, or year: the first capture in each. changes: skip a capture whose content matches the one before it. |
| `only_successful` | boolean | no | yes: keep only captures the site answered with HTTP 200. no (default): every status, redirects and revisit records included. |
| `only_html` | boolean | no | yes: keep only text/html captures, which drops images, scripts, and files on prefix, host, and domain searches. no (default): every type. |
| `newest_first` | boolean | no | yes: return the newest captures first, in one index request. no (default): oldest first. |
| `max_snapshots_per_url` | number | no | Captures to return for each address or domain, 1 to 10,000. Default 100, or 1 with Closest to date. |
| `include_text` | boolean | no | yes: also read each HTML capture's archived page for its title, description, visible text, and word count, billed as a snapshot with text. Captures that are not HTML 200 pages are billed as a plain snapshot. no (default): index rows only. |
| `text_max_chars` | number | no | With Read page text: characters of page text to keep per capture, 200 to 50,000. Default 5,000. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "When did the Stripe pricing page change in 2019, and what did it say?"
- "List the pages archived on linear.app, one capture each."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `snapshot-row`, one capture from the index | $0.0043 | $0.004085 | $0.00387 | $0.003655 |
| `snapshot-text-row`, one capture with its page text | $0.008 | $0.0076 | $0.0072 | $0.0068 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Repeats, summaries, refused requests, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-wayback-machine-snapshots
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-wayback-machine-snapshots
- Publisher: Mamba Labs (mambalabsdev)
