---
name: github-repo-search-mcp
description: "MCP server for GitHub Repository Search. Public GitHub repositories by keyword, language, topic, and stars on the official API. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Github Repo Search MCP server (search_github_repositories) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Github Repo Search MCP"
  source: "https://github.com/mambalabsdev/mcp-github-repo-search"
  npm: "@mambalabsdev/mcp-github-repo-search"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Github Repo Search MCP

## What this does

Give search phrases and filters. The actor runs GitHub's official repository search and returns one row per public repository: full name, owner, description, language, topics, stars, forks, open issues, license, and created, updated, and pushed dates. Each phrase is one search; GitHub returns at most 1,000 repositories per search, so star ranges reach further. Without a token the run makes 10 searches a minute; with your own GitHub token, 30.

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
    "mamba-github-repo-search": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-github-repo-search"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_github_repositories`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `keywords` | array | no | Search phrases, for example web scraper or vector database. Each phrase is one search, combined with the filters below. One phrase per line. Leave empty to search on the filters alone. In Clay, put the column inside a one item list. |
| `language` | string | no | Only repositories in this main language, for example Python, TypeScript, or Go. |
| `topics` | array | no | Only repositories tagged with every one of these GitHub topics, for example llm or web-scraping. |
| `min_stars` | number | no | Only repositories with at least this many stars, for example 100. |
| `max_stars` | number | no | Only repositories with at most this many stars. With a minimum, this makes a range: use ranges to reach past GitHub's 1,000 results per search. |
| `created_after` | string | no | Only repositories created on or after this date, YYYY-MM-DD. |
| `pushed_after` | string | no | Only repositories with a push on or after this date, YYYY-MM-DD. Use it to skip inactive projects. |
| `sort` | string | no | stars (default) lists the most starred first, forks the most forked, updated the most recently updated, best_match by GitHub's relevance. |
| `forks` | string | no | exclude (default) leaves forks out, include adds them, only returns forks alone. |
| `include_archived` | boolean | no | no (default) leaves archived, read only repositories out. yes keeps them. |
| `extra_qualifiers` | string | no | Advanced. Any other GitHub search qualifiers, added as written, for example license:mit in:readme or user:apify. See docs.github.com/en/search-github/searching-on-github/searching-for-repositories. |
| `max_repos_per_search` | number | no | Stop each search after this many repository rows. Default 100. GitHub returns at most 1,000 per search. |
| `github_token` | string | no | Optional. Your own GitHub personal access token; it needs no scopes for public repositories. With it the run makes 30 searches a minute instead of 10. It is stored encrypted by Apify, sent only to api.github.com, and never written to a row or a log. |
| `max_charge_usd` | string | no | Stop the run before its charges pass this amount in USD. Empty for no cap beyond the one set in Apify. |

## Example prompts

- "Find the most starred Python web scraping repositories."
- "List TypeScript repositories tagged llm with at least 1,000 stars pushed since 2026-09-01."
- "Search GitHub for vector database projects created this year."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `repo-row`, one repository | $0.0025 | $0.002375 | $0.00225 | $0.002125 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Searches with no match, repeats across searches, a rate limit, a refused token or query, API errors, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-github-repo-search
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-github-repo-search
- Publisher: Mamba Labs (mambalabsdev)
