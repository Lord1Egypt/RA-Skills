---
name: company-discovery-list-builder-mcp
description: "MCP server for the Mamba Labs Company Discovery List Builder actor on Apify. Market definition in, companies out: companies hiring for a role, or US SEC filers whose filings mention a phrase. Use when you want an AI agent to call the Company Discovery List Builder MCP server (build_company_list) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Company Discovery List Builder MCP"
  source: "https://github.com/mambalabsdev/mcp-company-discovery-list-builder"
  npm: "@mambalabsdev/mcp-company-discovery-list-builder"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Company Discovery List Builder MCP

## What this does

MCP server for the Mamba Labs [Company Discovery List Builder](https://apify.com/mambalabs/company-discovery-list-builder) actor on Apify.

Market in, companies out. Give it role keywords and a location and it returns the companies currently hiring for that. A second mode returns US SEC filers whose filings contain your phrase. No paid data source is involved.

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
    "mamba-company-discovery-list-builder": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-company-discovery-list-builder"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `build_company_list`.

## Inputs

### `build_company_list`

Market in, companies out. Give it role keywords and a location and it returns the companies currently hiring for that. A second mode returns US SEC filers whose filings contain your phrase. No paid data source is involved.

| Input | Type | Required | Notes |
| --- | --- | --- | --- |
| `mode` | enum | yes | hiring returns companies currently hiring for your role keywords, built from a live index of public Greenhouse and Ashby job boards. filings returns US SEC filers whose filings contain your phrase. One of: `hiring`, `filings`. |
| `role_keywords` | string | no | Comma separated. Matched as whole words against live job titles, so account executive matches Enterprise Account Executive and does not match Executive Assistant. Leave empty to match any role. Used in hiring mode. |
| `filing_phrase` | string | no | Exact phrase searched in SEC filings, for example agentic AI. Used in filings mode. |
| `filing_forms` | string | no | Comma separated SEC form types, for example 10-K,10-Q. Used in filings mode. Default: "10-K". |
| `location_contains` | string | no | Substring match against the job location string, for example London, Remote, New York. Locations are free text on every job board, so this is a plain substring test: Remote does not match US Remote. |
| `min_open_jobs` | string | no | Skip companies with fewer open roles than this. A rough size proxy. Sent as a string so it works from Clay. Default: "1". |
| `max_companies` | string | no | How many companies to return, 1 to 2000. Sent as a string so it works from Clay. You are billed per company returned, not per company examined. Default: "100". |
| `resolve_domains` | boolean | no | Look up each company's website. On by default: it adds roughly a second per company and about two thirds of companies resolve. Set false for a faster list without domains. Check domain_status and domain_confidence before trusting a result. Default: true. |
| `refresh_universe` | boolean | no | Force a fresh Common Crawl enumeration instead of the cached one. The cached universe is rebuilt about monthly on its own, so leave this off unless you need the newest crawl. Default: false. |
| `max_charge_usd` | number | no | Optional cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. Omit to rely on the maximum cost per run set in Apify. |

## What it does and does not do

It is a thin client for the Apify actor. It passes your input through and returns the actor's output unchanged. Every behavior described above lives in the actor, not here.

Errors are surfaced, never swallowed. An invalid input, an invalid token, an exhausted balance, a timeout, or a run that returns anything other than a dataset all come back as an explicit tool error rather than as an empty result.

The tool starts the actor run and polls it to a finished status, so a long run is not cut off at 300 seconds. The run is allowed 1,800 seconds. If it is still going two minutes after that, the call stops waiting and returns the run ID with a link to it in the Apify Console, where the results land when it finishes. A run that does not succeed comes back as an error with its run ID and status.

## Source

- Repository: https://github.com/mambalabsdev/mcp-company-discovery-list-builder
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-company-discovery-list-builder
- Publisher: Mamba Labs (mambalabsdev)
