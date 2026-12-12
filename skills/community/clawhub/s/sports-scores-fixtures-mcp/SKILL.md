---
name: sports-scores-fixtures-mcp
description: "MCP server for Sports Scores and Fixtures. Scores, live status, and fixtures by date for NBA, NFL, NHL, MLB, soccer, and UFC. Runs on Apify. Use when you want an AI agent to call the Sports Scores and Fixtures MCP server (get_sports_scores_fixtures) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Sports Scores and Fixtures MCP"
  source: "https://github.com/mambalabsdev/mcp-sports-scores-fixtures"
  npm: "@mambalabsdev/mcp-sports-scores-fixtures"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Sports Scores and Fixtures MCP

## What this does

Give leagues and a date or date range. The actor reads ESPN's public scoreboard and returns one row per game with teams, status, score, period scores, winner, start time, and venue. Refused reads and summary rows are free.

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
    "mamba-sports-scores-fixtures": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-sports-scores-fixtures"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_sports_scores_fixtures`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `leagues` | array | no | ESPN league paths such as basketball/nba or soccer/eng.1, or names such as nfl, premier league, champions league, college football, ufc. Empty means NBA, NFL, NHL, MLB, and the Premier League. Tennis is not read here. |
| `date_from` | string | no | First schedule day as YYYY-MM-DD, or today, yesterday, or tomorrow. ESPN files games by US Eastern time. |
| `date_to` | string | no | Last schedule day. Empty means the same as date from. A run reads at most 62 days and 400 league days. |
| `statuses` | array | no | scheduled, live, final, postponed, canceled, suspended, delayed, other, or the shortcuts finished and upcoming. Empty means all. |
| `teams` | array | no | Keep games where a team or fighter name or abbreviation holds one of these words, such as celtics or BOS. |
| `max_games` | number | no | Stop after this many game rows. Default 500. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Get last night's NBA and NHL results."
- "Show today's Premier League and Champions League games."
- "List every Celtics game in November 2026."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `game-row`, one game | $0.0018 | $0.00171 | $0.00162 | $0.00153 |
| `empty-read`, one league and day with no fitting game, after the first 2 free | $0.001 | $0.00095 | $0.0009 | $0.00085 |
| `apify-actor-start`, per run start | $0.002 | $0.002 | $0.002 | $0.002 |

Summary rows, refused reads, refused input, and the first 2 empty reads are free. Mamba Labs pays the platform costs of the run. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-sports-scores-fixtures
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-sports-scores-fixtures
- Publisher: Mamba Labs (mambalabsdev)
