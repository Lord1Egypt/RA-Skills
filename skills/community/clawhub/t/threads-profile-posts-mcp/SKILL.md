---
name: threads-profile-posts-mcp
description: "MCP server for Threads Profile and Posts: public Threads profiles with follower counts and their newest posts. Use when you want an AI agent to call the Threads Profile and Posts MCP server (get_threads_profiles) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Threads Profile and Posts MCP"
  source: "https://github.com/mambalabsdev/mcp-threads-profile-posts"
  npm: "@mambalabsdev/mcp-threads-profile-posts"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Threads Profile and Posts MCP

## What this does

Takes Threads usernames or profile links and returns one row per profile with follower count, bio, bio links, and verified mark, plus one row per post the logged out profile page shows, with text, date, likes, replies, reposts, quotes, and media links.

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
    "mamba-threads-profile-posts": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-threads-profile-posts"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_threads_profiles`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `profiles` | array | no | Threads usernames (zuck or @zuck) or profile links (https://www.threads.com/@zuck, threads.net links work too). A post link is read as its author's profile. In Clay, wrap a column in a one item list. |
| `include_posts` | boolean | no | yes (default): one row per post the profile page shows to a logged out visitor, the newest threads with the author's own continuation posts. no: profile rows only. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Free rows are always returned. |

## Example prompts

- "How many Threads followers do zuck and mosseri have, and what did each post last?"
- "Get the Threads bio and bio links for these 20 creators."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `profile-row`, one profile | $0.004 | $0.0038 | $0.0036 | $0.0034 |
| `post-row`, one post | $0.0035 | $0.003325 | $0.00315 | $0.002975 |
| `apify-actor-start`, per run start | $0.006 | $0.006 | $0.006 | $0.006 |

Names with no public profile, refused requests, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-threads-profile-posts
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-threads-profile-posts
- Publisher: Mamba Labs (mambalabsdev)
