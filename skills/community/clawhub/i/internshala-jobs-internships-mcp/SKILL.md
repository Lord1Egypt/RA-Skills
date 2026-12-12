---
name: internshala-jobs-internships-mcp
description: "MCP server for Internshala Jobs and Internships. India jobs and internships by category and city from public listing pages. Runs on Apify. Use when you want an AI agent to call the Internshala Jobs Internships MCP server (search_internshala_listings) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Internshala Jobs Internships MCP"
  source: "https://github.com/mambalabsdev/mcp-internshala-jobs-internships"
  npm: "@mambalabsdev/mcp-internshala-jobs-internships"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Internshala Jobs Internships MCP

## What this does

Give categories, locations, and a listing type, or Internshala listing URLs. The actor reads Internshala's public category and city listing pages and returns one row per listing: title, company, locations, salary or stipend, experience or duration, skills, categories, posted age, and the listing link. It does not open listing detail pages.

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
    "mamba-internshala-jobs-internships": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-internshala-jobs-internships"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_internshala_listings`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `categories` | array | no | Internshala categories, for example marketing, data science, sales, or web development. Each category is one search per location and listing type. Use the words from internshala.com listing URLs. In Clay, put the column inside a one item list. |
| `locations` | array | no | Cities, for example bangalore, mumbai, or delhi, or work from home. Leave empty for all of India. |
| `listing_type` | string | no | jobs (default), internships, or both. |
| `listing_urls` | array | no | Optional. Internshala listing page URLs under internshala.com/jobs/ or /internships/, for example https://internshala.com/jobs/marketing-jobs-in-bangalore/. Search pages, detail pages, and URLs with a query string are refused, because robots.txt disallows them. |
| `max_results_per_search` | number | no | At most this many listings per search, up to 2,000. Default 100. Internshala shows about 60 listings per page. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Find marketing jobs in Bangalore on Internshala."
- "List work from home data science internships on Internshala."
- "Which companies are hiring freshers for sales in Mumbai on Internshala?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `listing-row`, one listing | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

Searches with no listing page, pages past the end, repeats across searches, refused pages, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-internshala-jobs-internships
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-internshala-jobs-internships
- Publisher: Mamba Labs (mambalabsdev)
