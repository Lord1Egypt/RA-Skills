---
name: linkedin-company-page-details-mcp
description: "MCP server for LinkedIn Company Page Details: company size, industry, website, and followers from public LinkedIn pages. Use when you want an AI agent to call the LinkedIn Company Page Details MCP server (get_linkedin_company_details) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "LinkedIn Company Page Details MCP"
  source: "https://github.com/mambalabsdev/mcp-linkedin-company-page-details"
  npm: "@mambalabsdev/mcp-linkedin-company-page-details"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# LinkedIn Company Page Details MCP

## What this does

Takes LinkedIn company URLs or slugs and returns one row per company with industry, size band, employees on LinkedIn, followers, website, headquarters, type, founded, specialties, About text, similar companies, and recent posts.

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
    "mamba-linkedin-company-page-details": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-linkedin-company-page-details"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_linkedin_company_details`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `companies` | array | no | LinkedIn company page URLs (https://www.linkedin.com/company/stripe), or slugs (stripe). Showcase pages work too. Numeric company IDs are not readable without a login and come back as free rows. Each company is read once per run. From Clay, wrap a column in a one item list. |
| `include_similar_pages` | boolean | no | yes (default) adds the similar companies LinkedIn shows, as a JSON list. Free; no extra request. |
| `include_recent_posts` | boolean | no | yes (default) adds the recent posts the public page shows, as a JSON list of url, date, text, and likes. Free; no extra request. |
| `max_companies` | number | no | Optional. Read at most this many companies from the list. Default and maximum 5000. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Free rows are always returned. |

## Example prompts

- "Get the LinkedIn company details for Stripe and HubSpot."
- "How many employees does Notion list on LinkedIn, and what is its size band?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `company-row`, one company page read | $0.0032 | $0.00304 | $0.00288 | $0.00272 |
| `apify-actor-start`, per run start | $0.006 | $0.006 | $0.006 | $0.006 |

Pages that are missing or blocked, and refused input, are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-linkedin-company-page-details
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-linkedin-company-page-details
- Publisher: Mamba Labs (mambalabsdev)
