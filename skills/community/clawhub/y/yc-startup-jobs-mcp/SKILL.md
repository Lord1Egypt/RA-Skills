---
name: yc-startup-jobs-mcp
description: "MCP server for Y Combinator Startup Jobs: Work at a Startup jobs by role, company, or YC batch. Use when you want an AI agent to call the Yc Startup Jobs MCP server (get_yc_startup_jobs) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Yc Startup Jobs MCP"
  source: "https://github.com/mambalabsdev/mcp-yc-startup-jobs"
  npm: "@mambalabsdev/mcp-yc-startup-jobs"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Yc Startup Jobs MCP

## What this does

Takes roles, YC company slugs, YC batches, or YC industries, and returns one row per open job on Work at a Startup with title, company, YC batch, location, salary, equity, visa, and experience. Job details add the full description and skills.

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
    "mamba-yc-startup-jobs": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-yc-startup-jobs"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_yc_startup_jobs`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `roles` | array | no | Work at a Startup role pages: eng, design, product, science, sales, marketing, support, operations, recruiting, finance, or legal. Logged out, each role page lists the newest 30 jobs for that role. |
| `companies` | array | no | YC company slugs or URLs, for example nox-metals, https://www.workatastartup.com/companies/nox-metals, or https://www.ycombinator.com/companies/nox-metals. Returns every open job the company lists. |
| `batches` | array | no | YC batches, for example S25, W24, or Summer 2025. Reads every company YC's directory marks as hiring in that batch, up to the company limit, then each company's jobs. |
| `industries` | array | no | YC industry names as the YC directory uses them, for example Fintech, B2B, or Healthcare. Works like batches. |
| `job_urls` | array | no | Optional. Work at a Startup job pages, https://www.workatastartup.com/jobs/<number>. A job URL always returns a job detail row. |
| `max_jobs_per_source` | number | no | Jobs to return for each role, company, batch, or industry. Default 100, maximum 5000. A role page holds at most 30. |
| `max_companies_per_source` | number | no | Hiring companies to read for each batch or industry. Default 50, maximum 500. |
| `include_details` | boolean | no | yes reads each job page and adds the full description, skills, equity, visa, experience, and company details, charged as a job detail row instead of a job row. Default no. |
| `dedupe` | boolean | no | yes (default) returns each job once per run, so a job found by two sources is charged once. no returns it again on each source, charged each time. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount, counting the run start. Summary rows are always returned. |

## Example prompts

- "List open engineering jobs at Y Combinator startups with salaries."
- "Find every open job at hiring companies from YC batch S25."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `job-row`, one job from a role or company page | $0.001 | $0.00095 | $0.0009 | $0.00085 |
| `job-detail-row`, one job with its job page read | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.006 | $0.006 | $0.006 | $0.006 |

Repeats, empty sources, summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-yc-startup-jobs
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-yc-startup-jobs
- Publisher: Mamba Labs (mambalabsdev)
