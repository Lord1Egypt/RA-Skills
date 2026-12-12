---
name: likee-creators-videos-mcp
description: "MCP server for Likee Creator Profiles and Videos: Likee creators, their public videos, and popular creators by country. Use when you want an AI agent to call the Likee Creators Videos MCP server (get_likee_creators_videos) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Likee Creators Videos MCP"
  source: "https://github.com/mambalabsdev/mcp-likee-creators-videos"
  npm: "@mambalabsdev/mcp-likee-creators-videos"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Likee Creators Videos MCP

## What this does

Takes Likee IDs, likee.video links, or country codes and returns one row per creator with followers, likes, and social handles, with optional public videos per creator, and can list Likee's popular creators for a country.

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
    "mamba-likee-creators-videos": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-likee-creators-videos"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_likee_creators_videos`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `creators` | array | no | Likee IDs (HouseofB or @HouseofB) or likee.video links (https://likee.video/@HouseofB). Each creator returns one row with followers, total likes, level, verified label, bio, and linked social handles. |
| `popular_countries` | array | no | Optional. 2 letter country codes such as US, RU, PK, or EG. Each code returns Likee's popular creator list for that country, and each creator on it gets a creator row. For a country where Likee keeps no list of its own, Likee answers with its default list. |
| `max_popular_per_country` | number | no | How many creators to keep from each country's popular list, in Likee's order. Default 20, maximum 100. |
| `include_videos` | boolean | no | yes to add one row per public video of each creator, newest first. Default no. |
| `max_videos_per_creator` | number | no | Videos to return per creator, newest first. Default 20, maximum 500. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "How many followers and total likes does the Likee creator HouseofB have?"
- "List the 10 newest Likee videos of HouseofB with plays and likes."
- "Who are the top 20 popular Likee creators in Russia right now?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `creator-row`, one creator | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `video-row`, one video | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `apify-actor-start`, per run start | $0.003 | $0.003 | $0.003 | $0.003 |

Creators that do not exist, removed accounts, popular list summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-likee-creators-videos
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-likee-creators-videos
- Publisher: Mamba Labs (mambalabsdev)
