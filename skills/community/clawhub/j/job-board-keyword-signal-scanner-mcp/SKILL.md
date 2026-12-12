---
name: job-board-keyword-signal-scanner-mcp
description: "MCP server for Job Board Keyword Signal Scanner. Scans Greenhouse, Lever, Ashby, Workday, and Rippling for roles in any category via Apify. Clay-ready output. Use when you want an AI agent to call the Job Board Keyword Signal Scanner MCP server (scan_job_board_keywords) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Job Board Keyword Signal Scanner MCP"
  source: "https://github.com/mambalabsdev/mcp-job-board-keyword-signal-scanner"
  npm: "@mambalabsdev/mcp-job-board-keyword-signal-scanner"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Job Board Keyword Signal Scanner MCP

## What this does

Give it a company domain and a set of role categories, and it scans Greenhouse, Lever, Ashby, Workday, and Rippling for matching open roles. Pick from GTM, Engineering, Finance, Operations, Executive, or pass your own custom keywords. You get back a flat row of matched role counts and titles per category, ready for Clay, a CRM, or an AI agent workflow. All of the scanning runs on Apify. This package is a thin client that calls the actor and hands back the result.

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
    "mamba-job-board-keyword-signal-scanner": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-job-board-keyword-signal-scanner"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `scan_job_board_keywords`.

## Inputs

Every input the tool accepts, generated from the server's own tool list.

| Input | Type | Required | Description |
| --- | --- | --- | --- |
| `company_domain` | string | yes | Bare company domain without https:// and without a trailing slash. Example: stripe.com |
| `role_categories` | array of `GTM`, `Engineering`, `Finance`, `Operations`, `Executive`, `Marketing`, `HR`, `CustomerSuccess`, `Data`, `Product`, `Legal`, `Design`, `Custom` | yes | One or more role categories to scan for. Twelve categories plus Custom, which is used together with custom_keywords. Matching on the actor side is case insensitive and ignores separators, so customer_success and Customer Success both reach CustomerSuccess, and sales resolves to GTM. |
| `custom_keywords` | array of string | no | Keyword strings to match when Custom is included in role_categories. Required only if Custom is requested. |
| `enable_fallback` | boolean | no | If true, falls back to a pre-indexed job database when the live ATS cascade finds nothing. |
| `previous_roles_detected` | string | no | Comma-separated matched role titles from a previous run, used to compute newly added or removed roles. |
| `previous_run_date` | string | no | ISO date of the previous run, e.g. 2026-03-15. Used for tracking changes over time. |
| `max_charge_usd` | number | no | Optional spending cap for this call, in USD. The actor stops before any charge that would take the run past this amount and keeps every row already charged. |

## Example prompts

- "Is stripe.com hiring engineers? Scan their job board for Engineering roles."
- "Check openai.com for GTM and Executive openings."
- "Scan figma.com for Finance and Operations roles."
- "Look for roles matching 'machine learning' and 'platform' at datadoghq.com using custom keywords."

## Pricing

You pay per event on Apify, billed to your own Apify account. Prices from the live pricing record, read 2026-10-16:

| Event | Price per event (USD) | Fires when |
| --- | --- | --- |
| `apify-default-dataset-item` | $0.05 on the Free plan, down to $0.0425 on higher Apify plans | Single result in the default dataset. |
| `apify-actor-start` | $0.00005 | Charged when the Actor starts running. Number of events charged depends on Actor memory (one event per GB, minimum one event). |

The [actor's Apify page](https://apify.com/mambalabs/job-board-keyword-signal-scanner) carries the current prices. Running this server consumes Apify credits.

## Source

- Repository: https://github.com/mambalabsdev/mcp-job-board-keyword-signal-scanner
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-job-board-keyword-signal-scanner
- Publisher: Mamba Labs (mambalabsdev)
