---
name: github-followers-following-export-mcp
description: "MCP server for GitHub Followers and Following Export. Full follower and following lists of public GitHub accounts, with a completeness report per list. No GitHub login needed. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Github Followers Following Export MCP server (export_github_followers_following) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Github Followers Following Export MCP"
  source: "https://github.com/mambalabsdev/mcp-github-followers-following-export"
  npm: "@mambalabsdev/mcp-github-followers-following-export"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Github Followers Following Export MCP

## What this does

Give GitHub usernames or profile URLs. For each one you get a row per follower or followed account, with login, name, company, location, bio, profile URL, and user ID, and a free report row per list that states the count GitHub declares and whether the list was read to the end.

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
    "mamba-github-followers-following-export": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-github-followers-following-export"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `export_github_followers_following`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `users` | array | no | Usernames or profile URLs of public GitHub accounts, up to 100 a run. Clay users: wrap a column in a one item list. |
| `list` | string | no | followers, following, or both (default). |
| `max_results_per_list` | number | no | Rows to return per list, from 1 to 100000. Default 1000. Each row is charged. Large lists also need a longer run timeout: about 400 rows a minute. |
| `github_token` | string | no | Optional. Your own GitHub token reads through the REST API at up to 5,000 requests an hour, with login, user ID, and avatar only: no name, company, location, or bio. Never stored or logged. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Export who sindresorhus follows on GitHub."
- "Get the first 500 followers of octocat with their locations."
- "Did this export reach the end of the followers list?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `user-row`, one follower or followed account returned | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.0015 | $0.0015 | $0.0015 | $0.0015 |

List reports, a user with no public account, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-github-followers-following-export
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-github-followers-following-export
- Publisher: Mamba Labs (mambalabsdev)
