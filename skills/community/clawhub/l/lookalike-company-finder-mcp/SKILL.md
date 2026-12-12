---
name: lookalike-company-finder-mcp
description: "MCP server for Lookalike Company Finder. Find companies similar to your best customers or a competitor, ranked by a 0 to 100 similarity score with the evidence behind it. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Lookalike Company Finder MCP server (find_lookalike_companies) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Lookalike Company Finder MCP"
  source: "https://github.com/mambalabsdev/mcp-lookalike-company-finder"
  npm: "@mambalabsdev/mcp-lookalike-company-finder"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Lookalike Company Finder MCP

## What this does

Candidates come from the seed's "alternatives", "vs", and "competitors" search result pages and from the products list articles name, matched to their own sites. Each candidate homepage is read and compared with the seeds: shared distinctive words, search mentions, whether a comparison names it, and shared tools. Optional checks start Mamba Labs actors as child runs: Website Phrase and Business Model Classifier (on by default), B2B Reddit Conversation Monitor, and Integration and Marketplace Presence Mapper; Apify bills each to your account at its own prices. Review sites, list articles, and media are never returned.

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
    "mamba-lookalike-company-finder": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-lookalike-company-finder"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_lookalike_companies`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and booleans are sent as strings.

| Input | Type | Description |
|---|---|---|
| `seed_domains` | array | One to ten seed company domains |
| `seed_domain` | string | One seed domain |
| `max_results` | string | 1 to 100. Default 25 |
| `min_score` | string | 0 to 100. Default 20 |
| `use_classifier` | string | Business model check, child run. Default true |
| `classify_top_n` | string | 1 to 50. Default 15 |
| `use_reddit` | string | Reddit co-mentions, child run. Default false |
| `use_marketplaces` | string | Marketplace overlap, child run. Default false |
| `exclude_domains` | array | Domains never to return |
| `max_charge_usd` | string | Optional cost cap for the run |

## Example prompts

- "Find 25 companies similar to smartlead.ai and instantly.ai, best match first."
- "Which companies look like gong.io? Show why each one ranks where it does."
- "Build a lookalike list from my three best customers, excluding mycompany.com."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `lookalike-company`, per company returned | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `apify-actor-start`, per run start | $0.0005 | $0.0005 | $0.0005 | $0.0005 |

The seed summary row, no results rows, and error rows are free. The optional checks start Mamba Labs actors from your Apify account, billed at their own prices: Website Phrase and Business Model Classifier per domain classified, B2B Reddit Conversation Monitor per thread and summary row, Integration and Marketplace Presence Mapper per listing found.

## Source

- Repository: https://github.com/mambalabsdev/mcp-lookalike-company-finder
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-lookalike-company-finder
- Publisher: Mamba Labs (mambalabsdev)
