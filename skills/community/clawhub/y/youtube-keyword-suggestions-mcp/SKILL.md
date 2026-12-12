---
name: youtube-keyword-suggestions-mcp
description: "MCP server for YouTube Keyword Suggestions: YouTube autocomplete keyword research with A to Z expansion. Use when you want an AI agent to call the Youtube Keyword Suggestions MCP server (get_youtube_keyword_suggestions) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Youtube Keyword Suggestions MCP"
  source: "https://github.com/mambalabsdev/mcp-youtube-keyword-suggestions"
  npm: "@mambalabsdev/mcp-youtube-keyword-suggestions"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Youtube Keyword Suggestions MCP

## What this does

Takes seed keywords and returns YouTube's search suggestions for each, expanded with letters, question words, or prepositions, as one row per unique suggestion with its rank, plus a free summary row per seed.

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
    "mamba-youtube-keyword-suggestions": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-youtube-keyword-suggestions"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_youtube_keyword_suggestions`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `keywords` | array | no | One seed per item, for example lofi music or how to edit videos. Up to 500 seeds per run. As text, put one seed per line. |
| `expand` | string | no | a-z (default): the seed, then the seed followed by each letter a to z (27 queries). questions: the seed, then how, what, why, when, where, which, who, can, is, does, will, and are before it (13 queries). prepositions: the seed, then for, with, without, to, vs, near, like, in, and on after it (10 queries). all: all three (48 queries). none: the seed only (1 query). |
| `country` | string | no | Two letter country code for the suggestions, for example US, GB, DE, IN. Default US. |
| `language` | string | no | Two letter language code, for example en, de, es, ja. Default en. |
| `max_suggestions_per_keyword` | number | no | Unique suggestions returned per seed, across all its queries. Default 300, maximum 1000. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Give me YouTube keyword ideas for lofi music in the US, expanded A to Z."
- "What do people search on YouTube that starts with how to edit videos, in Germany in German?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `suggestion-row`, one unique suggestion | $0.0003 | $0.000285 | $0.00027 | $0.000255 |
| `apify-actor-start`, per run start | $0.004 | $0.004 | $0.004 | $0.004 |

Repeats within a seed, keyword summaries, seeds with no suggestion, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-youtube-keyword-suggestions
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-youtube-keyword-suggestions
- Publisher: Mamba Labs (mambalabsdev)
