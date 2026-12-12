---
name: discord-server-directory-mcp
description: "MCP server for Discord Server Directory: public Discord servers by keyword or category with member counts. Use when you want an AI agent to call the Discord Server Directory MCP server (search_discord_servers) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Discord Server Directory MCP"
  source: "https://github.com/mambalabsdev/mcp-discord-server-directory"
  npm: "@mambalabsdev/mcp-discord-server-directory"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Discord Server Directory MCP

## What this does

Takes search terms, a category, or discord.com/servers links and returns one row per public Discord server with name, description, member and online counts, and directory link, plus the invite link, keywords, and category when details are on.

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
    "mamba-discord-server-directory": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-discord-server-directory"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_discord_servers`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `search_terms` | array | no | Keywords to search, one per line, such as minecraft or python. Discord answers at most 72 servers per search term. |
| `category` | string | no | Optional. One of gaming, music, education, science & tech, or entertainment. With search terms it limits each search to that category. With no search term it browses the whole category, most popular first, up to 1000 servers. |
| `servers` | array | no | Optional. discord.com/servers links or server ids, to read one server's directory page each: invite link, keywords, category, boosts, and creation date. Invite links (discord.gg) are not accepted, because they are not directory pages. |
| `max_servers_per_search` | number | no | Servers to return per search term or category, in Discord's order. Default 24. A search term returns at most 72; a category browse up to 1000. |
| `details` | boolean | no | yes or no. Default no. yes reads each found server's directory page and adds the invite link, keywords, category, boost count, creation date, and reasons to join, at the detail row price. |
| `match_query` | boolean | no | yes or no. Default yes. For a rare or misspelled term Discord's search returns loosely related servers. yes skips a results page where no server holds a word of the search term in its name or description; those servers are not charged. On a page with a match, every server is kept in Discord's order. |
| `min_members` | number | no | Optional. Skip servers with fewer members than this. Skipped servers are not charged. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find the 20 largest Discord servers about Python programming, with their member counts."
- "List public Discord servers about crypto trading with over 10,000 members and their invite links."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `server-row`, one server from a search | $0.0035 | $0.003325 | $0.00315 | $0.002975 |
| `server-detail-row`, one server with its page read | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Search summaries, loosely related servers, servers below your member minimum, servers with no directory page, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-discord-server-directory
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-discord-server-directory
- Publisher: Mamba Labs (mambalabsdev)
