---
name: sec-edgar-filings-search-mcp
description: "MCP server for SEC EDGAR Filings Search: SEC filings by company, form, date, and full text. Use when you want an AI agent to call the Sec Edgar Filings Search MCP server (search_sec_filings) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Sec Edgar Filings Search MCP"
  source: "https://github.com/mambalabsdev/mcp-sec-edgar-filings-search"
  npm: "@mambalabsdev/mcp-sec-edgar-filings-search"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Sec Edgar Filings Search MCP

## What this does

Takes tickers, CIK numbers, or company names and returns their SEC EDGAR filings, newest first, or takes phrases and returns the filing documents whose text matches. Filters by form type and filing date.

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
    "mamba-sec-edgar-filings-search": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-sec-edgar-filings-search"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_sec_filings`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `companies` | array | no | Tickers (AAPL), SEC CIK numbers (320193), or company names (Apple Inc.). Each company returns its filings, newest first. A name must match an EDGAR company name exactly, legal form words such as Inc ignored. In Clay, put the column inside a one item list. |
| `search_phrases` | array | no | Phrases to search in the text of EDGAR filings and exhibits filed since 2001. Put a phrase in double quotes for an exact match, for example "going concern". Each phrase returns one row per matching document, most relevant first. |
| `forms` | array | no | Form types to keep, for example 10-K, 10-Q, 8-K, S-1, DEF 14A, 4, 13F-HR. Empty keeps every form type. |
| `include_amendments` | boolean | no | true (default) also keeps amended filings of the chosen form types, such as 10-K/A. false drops them. |
| `filed_after` | string | no | Optional date, YYYY-MM-DD. Keeps filings filed on or after this date. |
| `filed_before` | string | no | Optional date, YYYY-MM-DD. Keeps filings filed on or before this date. |
| `max_filings_per_source` | number | no | Most filing rows for each company and each phrase, 1 to 10000. Default 100. |
| `dedupe` | boolean | no | true (default) returns each filing document once per run, even when two companies or phrases find it. Repeats are not charged. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "List Apple's 8-K filings filed since 2026-01-01 with their item numbers."
- "Find 10-K filings from the last 60 days that mention "going concern"."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `filing-row`, one filing or matched filing document | $0.0015 | $0.001425 | $0.00135 | $0.001275 |
| `apify-actor-start`, per run start | $0.003 | $0.003 | $0.003 | $0.003 |

Repeats, companies not found, summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-sec-edgar-filings-search
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-sec-edgar-filings-search
- Publisher: Mamba Labs (mambalabsdev)
