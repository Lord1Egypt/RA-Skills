---
name: gtm-tech-stack-signal-scraper-mcp
description: "MCP server for GTM Tech Stack Signal Enrichment. Detects CRM, sequencer, and marketing automation tools from a company's public website via Apify. Clay-ready output. Use when you want an AI agent to call the GTM Tech Stack Signal Enrichment MCP server (detect_gtm_tech_stack) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "GTM Tech Stack Signal Enrichment MCP"
  source: "https://github.com/mambalabsdev/mcp-gtm-tech-stack-signal-scraper"
  npm: "@mambalabsdev/mcp-gtm-tech-stack-signal-scraper"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# GTM Tech Stack Signal Enrichment MCP

## What this does

Give it a company domain and it inspects the public-facing scripts and pages to detect the CRM, sequencer, and marketing automation tools in use. You get back per-tool boolean flags (HubSpot, Salesforce, Apollo, Gong, Intercom, Marketo), counts, and a composite tech stack signal, ready to drop into Clay, a CRM, or an AI agent workflow. All of the detection runs on Apify. This package is a thin client that calls the actor and hands back the result.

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
    "mamba-gtm-tech-stack-signal-scraper": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-gtm-tech-stack-signal-scraper"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `detect_gtm_tech_stack`.

## Inputs

Every input the tool accepts, generated from the server's own tool list.

| Input | Type | Required | Description |
| --- | --- | --- | --- |
| `domain` | string | no | Bare company domain without https:// and without a trailing slash. Example: stripe.com. Supply this, company_domain or url. |
| `company_domain` | string | no | Deprecated alias for domain, accepted by the actor for older callers. Prefer domain. |
| `url` | string | no | Deprecated alias for domain, accepted by the actor as a full company website URL. Prefer domain. |
| `domains` | array of string | no | A list of bare company domains to check in one run, one row per domain. The actor processes them in batches inside a single run, so a list costs one run start instead of one per domain. Use this or domain. |
| `crawl_additional_pages` | boolean | no | If true, crawls up to 2 additional pages per domain (pricing, product) to improve detection coverage. Slightly increases run time. Defaults to true when omitted. |
| `technologies` | array of `hubspot`, `salesforce`, `marketo`, `pardot`, `intercom`, `drift`, `apollo`, `outreach`, `gong`, `zoominfo` | no | Report only these tools instead of every detectable one, which is how you answer "is this company using X". Only the ten tools with a client side fingerprint are selectable; Clay, Salesloft, Instantly and Lemlist leave no trace on a website and cannot be detected from one. Detection is unchanged either way, so a filtered call costs the same and reuses the same cache. Omit for every tool. |
| `skipCache` | boolean | no | By default a clean detection is cached for 7 days and reused on repeat lookups, skipping the browser launch. Set true to force a fresh detection and ignore any cached result. |
| `max_charge_usd` | number | no | Optional spending cap for this call, in USD. The actor stops before any charge that would take the run past this amount and keeps every row already charged. |

## Example prompts

- "What GTM tools does stripe.com run? Check their tech stack."
- "Does openai.com use HubSpot or Salesforce? Detect their CRM."
- "Pull the marketing automation and sequencer signals for figma.com."
- "Detect the GTM tech stack for datadoghq.com and list every tool found."

## Pricing

You pay per event on Apify, billed to your own Apify account. Prices from the live pricing record, read 2026-10-16:

| Event | Price per event (USD) | Fires when |
| --- | --- | --- |
| `apify-default-dataset-item` | $0.015 on the Free plan, down to $0.0128 on higher Apify plans | Single result in the default dataset. |
| `apify-actor-start` | $0.00005 | Charged when the Actor starts running. Number of events charged depends on Actor memory (one event per GB, minimum one event). |

The [actor's Apify page](https://apify.com/mambalabs/gtm-tech-stack-signal-scraper) carries the current prices. Running this server consumes Apify credits.

## Source

- Repository: https://github.com/mambalabsdev/mcp-gtm-tech-stack-signal-scraper
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-gtm-tech-stack-signal-scraper
- Publisher: Mamba Labs (mambalabsdev)
