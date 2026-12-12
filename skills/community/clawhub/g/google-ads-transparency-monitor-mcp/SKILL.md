---
name: google-ads-transparency-monitor-mcp
description: "MCP server for Google Ads Transparency Monitor. See every Google ad a company runs: one row per ad from the Ads Transparency Center with format, first and last shown dates, creative link, and permalink, plus a company summary row with the total ad count b. Use when you want an AI agent to call the Google Ads Transparency Monitor MCP server (get_google_ads) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Google Ads Transparency Monitor MCP"
  source: "https://github.com/mambalabsdev/mcp-google-ads-transparency-monitor"
  npm: "@mambalabsdev/mcp-google-ads-transparency-monitor"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Google Ads Transparency Monitor MCP

## What this does

List the Google ads a company runs. Give a company domain (for example stripe.com) or an advertiser name, or lists of either. You get one row per ad with the advertiser, ad ID, format (text, image, or video), first and last shown dates, a creative link, and the ad's Transparency Center page, plus one summary row per input that says whether the company runs Google ads, how many (Google's own count band, for example 8,000 to 9,000), and in which formats. Rows with no ads, blocked requests, or a changed Google page come back free with a `row_status` saying so.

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
    "mamba-google-ads-transparency-monitor": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-google-ads-transparency-monitor"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_google_ads`.

## Inputs

Every buyer facing input of the live actor, unchanged. Omitted inputs take the actor's own defaults. Give one of `company_domain`, `advertiser_name`, `domains`, or `advertiser_names`.

| Input | Type | Required | Description |
|---|---|---|---|
| `company_domain` | string | no | A company website domain, for example stripe.com. |
| `advertiser_name` | string | no | An advertiser name as Google verifies it, for example Stripe, Inc. |
| `domains` | array | no | Several company domains. Up to 500 inputs per run. |
| `advertiser_names` | array | no | Several advertiser names. |
| `region` | string | no | anywhere, or a two letter country code such as US, GB, DE, or FR. Default anywhere. |
| `formats` | array | no | text, image, video. Omit for all formats. |
| `max_ads` | string | no | Ad rows per input, 1 to 1000. Default 50. |
| `since_days` | string | no | Only ads last shown in this many days; 0 for all. Default 90. |
| `include_summary` | string | no | true or false. Default true. |
| `max_charge_usd` | string | no | Optional cost cap for the run. |
| `skipCache` | string | no | true reads fresh results instead of the free 24 hour cache. Default false. |
| `proxy_mode` | string | no | auto, direct, or residential. Default auto. |

## Example prompts

- "Does notion.so run Google ads? How many, and in which formats?"
- "Show me the 10 most recent video ads HubSpot ran in the US."
- "For stripe.com, ramp.com, and brex.com, which ones advertised on Google in the last 30 days?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `ad-found`, per ad row returned | $0.0015 | $0.001425 | $0.00135 | $0.001275 |
| `company-summary`, per input with ads | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `apify-actor-start`, per run start | $0.0005 | $0.0005 | $0.0005 | $0.0005 |

Rows with no ads, blocked rows, changed source rows, error rows, and cached rows are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-google-ads-transparency-monitor
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-google-ads-transparency-monitor
- Publisher: Mamba Labs (mambalabsdev)
