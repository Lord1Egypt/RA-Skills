---
name: sequencer-event-poller-mcp
description: "MCP server for Sequencer Event Poller. Replies, bounces, unsubscribes, meetings, and LinkedIn replies from your own Instantly, Smartlead, HeyReach, and lemlist accounts, one row per event. Read only. Runs on Apify. Use when you want an AI agent to call the Sequencer Event Poller MCP server (poll_sequencer_events) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Sequencer Event Poller MCP"
  source: "https://github.com/mambalabsdev/mcp-sequencer-event-poller"
  npm: "@mambalabsdev/mcp-sequencer-event-poller"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Sequencer Event Poller MCP

## What this does

Pick a time window, for example the last 24 hours, and get every event from the sequencers you have keys for in one table: vendor, event type, when it happened, the lead's email, name, and company, the campaign, and the reply text where the vendor returns it. One free run summary row gives counts per vendor and event type and says whether each vendor was read, skipped, or refused the key. With only new events on, a scheduled run returns only events an earlier run has not returned.

The actor only reads. It never creates, edits, pauses, or sends anything in a sequencer, and it never creates a campaign.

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
    "mamba-sequencer-event-poller": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-sequencer-event-poller"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `poll_sequencer_events`.

## Inputs

Every buyer facing input of the actor except the four vendor keys, which are read from this server's environment, never from tool arguments. Omitted inputs take the actor's own defaults. Numbers and yes or no options are sent as text ("24", "true"), which is what the actor accepts; a value that does not parse comes back as one free row that names the field.

| Input | Type | Required | Description |
|---|---|---|---|
| `since_hours` | string | no | Look back this many hours, 1 to 2160, as text such as "24". Default 24. |
| `since`, `until` | string | no | Optional exact window in UTC. |
| `event_types` | array | no | Any of reply, linkedin_reply, bounce, unsubscribe, meeting_booked, interested, not_interested, out_of_office, connection_accepted, open, click. |
| `only_new` | string | no | "true" or "false". Skip events an earlier run returned. Default true. |
| `state_key` | string | no | Name for the only new events memory. |
| `instantly_campaign_ids`, `smartlead_campaign_ids`, `heyreach_campaign_ids`, `lemlist_campaign_ids` | array | no | Read only these campaigns. |
| `max_pages_per_query` | string | no | Pages of 100 records per vendor query, 1 to 100, as text. Default 20. |
| `max_events` | string | no | Event rows per run, up to 50000, as text. Default 5000. |
| `max_charge_usd` | string | no | Optional cost cap for the run. |

## Example prompts

- "Which leads replied in Smartlead or lemlist in the last 24 hours?"
- "List every bounce and unsubscribe across my sequencers this week."
- "Who replied on LinkedIn through HeyReach since Monday, and what did they say?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `event-row`, per sequencer event | $0.008 | $0.0076 | $0.0072 | $0.0068 |
| `apify-actor-start`, per run start | $0.001 | $0.001 | $0.001 | $0.001 |

The run summary row and already delivered events are free. Mamba Labs pays the platform costs of the run.

## Source

- Repository: https://github.com/mambalabsdev/mcp-sequencer-event-poller
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-sequencer-event-poller
- Publisher: Mamba Labs (mambalabsdev)
