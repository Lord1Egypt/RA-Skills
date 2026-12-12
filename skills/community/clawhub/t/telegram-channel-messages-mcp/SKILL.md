---
name: telegram-channel-messages-mcp
description: "MCP server for Telegram Channel Messages: posts from public Telegram channels with views and reactions. Use when you want an AI agent to call the Telegram Channel Messages MCP server (get_telegram_channel_messages) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Telegram Channel Messages MCP"
  source: "https://github.com/mambalabsdev/mcp-telegram-channel-messages"
  npm: "@mambalabsdev/mcp-telegram-channel-messages"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Telegram Channel Messages MCP

## What this does

Takes public Telegram channel usernames or t.me links and returns one row per message, newest first, with text, date, views, reactions, media links, links, and forward and reply details, plus a free summary row per channel.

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
    "mamba-telegram-channel-messages": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-telegram-channel-messages"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_telegram_channel_messages`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `channels` | array | no | Public channel usernames (durov or @durov) or links (https://t.me/durov, https://t.me/s/durov). A post link such as https://t.me/durov/542 starts reading at that post and goes back from there. Private invite links do not work: only public channels have a web preview. |
| `max_messages_per_channel` | number | no | Messages to read from each channel, newest first. Telegram shows 20 a page. Default 20, maximum 5000. |
| `since_date` | string | no | Optional. A date such as 2026-11-01, or a number of days back such as 7. Reading stops at the first older message. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Get the last 50 posts from the Telegram channel durov with their view counts."
- "What did the telegram channel post since November 1, and which post had the most views?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `message-row`, one channel message | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Channel summaries, service messages, channels with no public preview, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-telegram-channel-messages
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-telegram-channel-messages
- Publisher: Mamba Labs (mambalabsdev)
