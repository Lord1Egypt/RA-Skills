---
name: newsletter-sponsor-tracker-mcp
description: "MCP server for Newsletter Sponsor Tracker. Find who sponsors a newsletter, or which newsletters a brand sponsors, from public Substack, beehiiv, and RSS archives: sponsor, domain, placements, and issue links. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Newsletter Sponsor Tracker MCP server (track_newsletter_sponsors) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Newsletter Sponsor Tracker MCP"
  source: "https://github.com/mambalabsdev/mcp-newsletter-sponsor-tracker"
  npm: "@mambalabsdev/mcp-newsletter-sponsor-tracker"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Newsletter Sponsor Tracker MCP

## What this does

Two modes:

- **newsletter**: give `newsletter_urls`. You get one row per sponsor found in the newest issues: sponsor name, domain, link without tracking, placements, share of issues, first and last issue seen, and issue links, plus one free summary row per newsletter.
- **brand**: give `brand_name` and `brand_domain`. You get the newsletters whose recent issues carry a sponsor placement for the brand, found through Google results and confirmed in each newsletter's own issues.

Archives are read from Substack archive JSON, beehiiv and other sitemaps, or RSS. A placement is a short block with a sponsor label and the first outside link beside it.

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
    "mamba-newsletter-sponsor-tracker": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-newsletter-sponsor-tracker"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `track_newsletter_sponsors`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and booleans are sent as strings.

| Input | Type | Description |
|---|---|---|
| `mode` | string | newsletter (default) or brand |
| `newsletter_urls` | array | Newsletter mode. Home page links or domains, up to 100 |
| `brand_name` | string | Brand mode. The sponsor name |
| `brand_domain` | string | Brand mode. The sponsor domain |
| `newsletters_to_check` | string | Brand mode. 1 to 10. Default 10 |
| `issues_to_scan` | string | 1 to 200; at most 20 in brand mode. Default 20 |
| `since_days` | string | Date window in days. Default 365 |
| `max_charge_usd` | string | Optional cost cap for the run |

## Example prompts

- "Who sponsored Not Boring and Superhuman AI in the last 20 issues?"
- "Which newsletters has Attio sponsored recently?"
- "List the sponsors of these five AI newsletters with how often each appeared."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `sponsor-row`, per sponsor of one newsletter | $0.004 | $0.0038 | $0.0036 | $0.0034 |
| `brand-search`, brand mode only, once per run | $0.065 | $0.06175 | $0.0585 | $0.05525 |
| `apify-actor-start`, per run start | $0.0005 | $0.0005 | $0.0005 | $0.0005 |

Newsletter summary rows, no results rows, and error rows are free. The brand search event is charged when at least one candidate newsletter was read.

## Source

- Repository: https://github.com/mambalabsdev/mcp-newsletter-sponsor-tracker
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-newsletter-sponsor-tracker
- Publisher: Mamba Labs (mambalabsdev)
