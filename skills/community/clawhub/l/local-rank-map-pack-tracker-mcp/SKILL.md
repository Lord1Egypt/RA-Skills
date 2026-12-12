---
name: local-rank-map-pack-tracker-mcp
description: "MCP server for Local Rank and Map Pack Tracker. Google organic position, map pack position, and local finder position of a business for each keyword and location, searched from the location itself, with ratings, competitors, and rank change. Runs on Apify. Use when you want an AI agent to call the Local Rank Map Pack Tracker MCP server (track_local_rankings) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Local Rank Map Pack Tracker MCP"
  source: "https://github.com/mambalabsdev/mcp-local-rank-map-pack-tracker"
  npm: "@mambalabsdev/mcp-local-rank-map-pack-tracker"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Local Rank Map Pack Tracker MCP

## What this does

- Each place name is turned into coordinates and the Google search is placed at that point, so a check for Austin returns the Austin map pack.
- Per row: `organic_position` (up to 50 deep), `local_pack_position` (1 to 3), `local_finder_position` (top 20), and the matched listing's rating, review count, category, phone, website, and address.
- `top_organic_domains` and `top_local_businesses` name who holds the top spots.
- With `state_key`, each row carries the previous positions and the change, so a weekly schedule becomes a rank history.
- An empty position means not found in the positions checked. Blocked rows come back free with a `row_status` saying so.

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
    "mamba-local-rank-map-pack-tracker": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-local-rank-map-pack-tracker"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `track_local_rankings`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and booleans are sent as strings.

| Input | Type | Description |
|---|---|---|
| `keywords` | array | Search terms. Required |
| `locations` | array | Place names or coordinates. Required |
| `target_domain` | string | Your website. Give it, `business_name`, or both |
| `business_name` | string | The name on your Google Business Profile |
| `country` | string | Google market and proxy exit. Default US |
| `language` | string | Google interface language. Default en |
| `organic_depth` | string | 10, 20, 30, or 50. Default 10 |
| `include_local_finder` | string | true or false. Default true |
| `state_key` | string | Schedule name for change tracking |
| `max_charge_usd` | string | Optional cost cap for the run |

## Example prompts

- "Where does weplumbatx.com rank for plumber and emergency plumber in Austin and Round Rock?"
- "Check the map pack position of We Plumb LLC for drain cleaning in 30.2672,-97.7431."
- "Track my dental clinic for dentist near me in five London boroughs every week and show what changed."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `rank-check`, one keyword in one location, Google page one included | $0.055 | $0.05225 | $0.0495 | $0.04675 |
| `extra-page`, organic page 2 and up, or the local finder | $0.018 | $0.0171 | $0.0162 | $0.0153 |
| `apify-actor-start`, per run start | $0.002 | $0.002 | $0.002 | $0.002 |

Blocked and error rows are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-local-rank-map-pack-tracker
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-local-rank-map-pack-tracker
- Publisher: Mamba Labs (mambalabsdev)
