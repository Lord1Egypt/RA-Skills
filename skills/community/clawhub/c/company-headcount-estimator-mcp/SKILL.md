---
name: company-headcount-estimator-mcp
description: "MCP server for Company Headcount Estimator. Employee count band for any company domain from the LinkedIn company size in Google results, Wikidata, and the company site, with the source and a confidence score. Never opens linkedin.com. Runs on Apify. Clay-. Use when you want an AI agent to call the Company Headcount Estimator MCP server (estimate_company_headcount) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Company Headcount Estimator MCP"
  source: "https://github.com/mambalabsdev/mcp-company-headcount-estimator"
  npm: "@mambalabsdev/mcp-company-headcount-estimator"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Company Headcount Estimator MCP

## What this does

For each domain the actor reads, in order: the LinkedIn company size as Google prints it in its search results (a result counts only when it shows the domain as the company website; no request goes to linkedin.com), the employee count on Wikidata for the item whose official website is the domain, and the `numberOfEmployees` the homepage declares. It returns `employee_band`, `employee_band_min`, `employee_band_max`, an exact `employee_count` when a source gives one, `estimate_source`, `confidence` (0 to 1), and `sources_agree`, plus GitHub public members and open jobs as context. Rows with no size come back free with `row_status` `no_data`.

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
    "mamba-company-headcount-estimator": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-company-headcount-estimator"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `estimate_company_headcount`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Description |
|---|---|---|
| `domain` | string | One company domain |
| `company_name` | string | The name for that one domain; empty reads it from the homepage |
| `domains` | array | Up to 500 domains; `Name \| domain.com` passes the name |
| `sources` | array | Any of `linkedin`, `wikidata`, `homepage`, `github`, `jobs`; empty means all |
| `skip_cache` | string | true or false. Default false; a row from the last 7 days comes back free |
| `max_charge_usd` | string | Optional cost cap for the run |

The actor's `github_token` input is filled from this server's `GITHUB_TOKEN` environment variable when it is set.

## Example prompts

- "How many employees does linear.app have?"
- "Estimate the headcount band for these 20 domains and keep only the ones with 51 to 500 staff."
- "Which of these companies have more than 1,000 employees, and how sure is each answer?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `company-estimated`, per row with an employee band | $0.036 | $0.0342 | $0.0324 | $0.0306 |
| `apify-actor-start`, per run start (one per GB of run memory) | $0.0015 | $0.0015 | $0.0015 | $0.0015 |

No data, invalid input, error, and cached rows are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-company-headcount-estimator
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-company-headcount-estimator
- Publisher: Mamba Labs (mambalabsdev)
