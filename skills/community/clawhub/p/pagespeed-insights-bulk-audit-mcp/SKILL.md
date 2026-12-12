---
name: pagespeed-insights-bulk-audit-mcp
description: "MCP server for PageSpeed Insights Bulk Audit. Bulk Lighthouse scores and Core Web Vitals on your own Google API key. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Pagespeed Insights Bulk Audit MCP server (audit_pagespeed) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Pagespeed Insights Bulk Audit MCP"
  source: "https://github.com/mambalabsdev/mcp-pagespeed-insights-bulk-audit"
  npm: "@mambalabsdev/mcp-pagespeed-insights-bulk-audit"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Pagespeed Insights Bulk Audit MCP

## What this does

Give a list of URLs and your own free Google API key. The actor calls the official Google PageSpeed Insights API v5 for each URL on mobile, desktop, or both, and returns one flat row per URL and device: Lighthouse category scores, lab metrics, Chrome UX Report field data with a Core Web Vitals pass or fail, and the top 5 opportunities by estimated time saved. Calls run 4 at a time by default.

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
    "mamba-pagespeed-insights-bulk-audit": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-pagespeed-insights-bulk-audit"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `audit_pagespeed`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `api_key` | string | no | Your own Google API key with the PageSpeed Insights API enabled. Make one free in Google Cloud Console: APIs and Services, Credentials, Create credentials, API key, then enable PageSpeed Insights API. Google's free quota is 25,000 audits a day. The key is stored encrypted by Apify, sent only to googleapis.com, and never written to a row or a log. With no key the run writes one free row and audits nothing. |
| `urls` | array | no | Pages to audit, one per line, for example https://www.example.com/pricing. A domain with no scheme gets https:// added. Repeats are audited once. In Clay, put the column inside a one item list. |
| `strategy` | string | no | mobile (default), desktop, or both. both audits each URL twice and returns two rows. |
| `categories` | array | no | Which Lighthouse category scores to return: performance, accessibility, best-practices, seo. Default all four. Lab metrics and field data come with performance. |
| `locale` | string | no | Language for audit titles, for example en (default), de, or fr. |
| `include_opportunities` | boolean | no | yes (default) or no. With yes, each row lists up to 5 Lighthouse opportunities with the largest estimated time saving. |
| `max_urls` | number | no | Audit at most this many URLs per run, after repeats are removed. Default 100, up to 5,000. |
| `concurrency` | number | no | How many audits run at the same time, 1 to 8. Default 4. A per minute quota answer makes the actor wait 61 seconds and try again. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Run PageSpeed Insights on these 20 landing pages on mobile and tell me which fail Core Web Vitals."
- "Compare the mobile and desktop performance scores of stripe.com and adyen.com."
- "Which of these prospect websites load slowest on mobile?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `audit-row`, one URL audited on one device | $0.009 | $0.00855 | $0.0081 | $0.00765 |
| `apify-actor-start`, per run start | $0.006 | $0.006 | $0.006 | $0.006 |

A missing or refused key, a quota stop, a page Lighthouse could not load, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-pagespeed-insights-bulk-audit
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-pagespeed-insights-bulk-audit
- Publisher: Mamba Labs (mambalabsdev)
