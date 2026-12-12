---
name: public-feature-board-roadmap-monitor-mcp
description: "MCP server for Public Feature Board and Roadmap Monitor. Find a company's public feature board (Canny, Featurebase, Frill, UserVoice, Productboard) and get its top requests with votes and status, plus the integrations customers ask for. Runs on Apify. Cla. Use when you want an AI agent to call the Public Feature Board Roadmap Monitor MCP server (get_feature_board_requests) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Public Feature Board Roadmap Monitor MCP"
  source: "https://github.com/mambalabsdev/mcp-public-feature-board-roadmap-monitor"
  npm: "@mambalabsdev/mcp-public-feature-board-roadmap-monitor"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Public Feature Board Roadmap Monitor MCP

## What this does

- **Finds the board**: a link on the homepage, a board on the company's own subdomain, or a Canny, Featurebase, Frill, or UserVoice board named after the company that links back to its domain.
- **One board row per company**: platform, board URL, total posts, top request, status counts, and `integration_targets`, the products customers ask the company to integrate with.
- **One request row per request**: title, votes, status, comments, board, link, and `is_integration_request` with `integration_target`.
- **Monitoring**: with `only_new` and a `state_key`, only new requests, status changes, and vote jumps since the last run.

A company with no public board comes back free with a `row_status` saying so.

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
    "mamba-public-feature-board-roadmap-monitor": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-public-feature-board-roadmap-monitor"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_feature_board_requests`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and booleans are sent as strings.

| Input | Type | Description |
|---|---|---|
| `company_domain` | string | The company website domain, for example clickup.com. The actor reads the homepage for a link to a feedback board or public roadmap, then checks the common board addresses |
| `domains` | array | Several company domains, one per line. Each gets its own board row. Up to 200 per run |
| `board_urls` | array | Board addresses you already know, for example https://feedback.canny.io. With one domain and one board URL, the board is read as that company's board. A board URL on its own is read as a company of its own |
| `company_name` | string | With one domain only: the company name as its board shows it. Used to confirm a board found by name |
| `max_requests` | string | Request rows returned per company, most votes first, up to 100. 0 returns only the board row. Default 20 |
| `max_boards` | string | Boards or forums read per company, largest first, up to 5. Canny shows its top 10 and newest 10 requests on each board page. Default 2 |
| `integration_requests_only` | string | true to return only requests that ask for an integration. The board row still counts every request read. Default false |
| `probe_platform_slugs` | string | true (default) checks <name>.canny.io, <name>.featurebase.app, <name>.frill.co, and <name>.uservoice.com when the site links no board. A board found this way is used only when it links back to the company domain |
| `only_new` | string | true to return only requests that are new, changed status, or gained at least Min vote increase votes since the last run with the same state key. The board row is returned on every run. Default false |
| `min_vote_increase` | string | With only new on: the vote gain that makes a request count as changed. Default 5 |
| `state_key` | string | Names the saved request list, so separate schedules compare separately |
| `max_charge_usd` | string | Optional. The run stops before it would charge more than this |
| `proxy_mode` | string | auto (default) sends requests directly and moves a host to the Apify proxy default pool only when that host refuses. A reliability setting: proxy use adds nothing to your price |

## Example prompts

- "What are ClickUp's most requested features, and which integrations do its customers want?"
- "Find the public roadmap boards for descript.com, instantly.ai, and ahrefs.com and list their planned items."
- "Which new feature requests showed up on clickup.com's board since last week?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `board-found`, one company whose public feature board was found and read, with its top requests | $0.0038 | $0.00361 | $0.00342 | $0.00323 |
| `apify-actor-start`, per run start | $0.0005 | $0.0005 | $0.0005 | $0.0005 |

A company with no public board, a blocked board, a board with no readable request, and a Productboard portal returned as a link are free. Request rows carry no charge of their own.

## Source

- Repository: https://github.com/mambalabsdev/mcp-public-feature-board-roadmap-monitor
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-public-feature-board-roadmap-monitor
- Publisher: Mamba Labs (mambalabsdev)
