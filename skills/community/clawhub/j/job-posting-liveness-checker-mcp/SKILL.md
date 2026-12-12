---
name: job-posting-liveness-checker-mcp
description: "MCP server for Job Posting Liveness Checker. Check if job postings are still open, with posted date and age. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Job Posting Liveness Checker MCP server (check_job_posting_liveness) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Job Posting Liveness Checker MCP"
  source: "https://github.com/mambalabsdev/mcp-job-posting-liveness-checker"
  npm: "@mambalabsdev/mcp-job-posting-liveness-checker"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Job Posting Liveness Checker MCP

## What this does

Give job posting URLs from Greenhouse, Lever, Ashby, Workday, or SmartRecruiters. The actor asks each ATS's own public job API whether the posting is still served and returns live or closed, the posted date, the age in days, and the last time a run on your account saw it live. A posting counts as closed only after the company's board itself answers, so a wrong board name is never reported as closed.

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
    "mamba-job-posting-liveness-checker": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-job-posting-liveness-checker"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `check_job_posting_liveness`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `job_urls` | array | no | Posting URLs from Greenhouse (boards.greenhouse.io, job-boards.greenhouse.io, or a company site with ?gh_jid=), Lever (jobs.lever.co), Ashby (jobs.ashbyhq.com), Workday (*.myworkdayjobs.com), or SmartRecruiters (jobs.smartrecruiters.com). Up to 5,000 per run. From Clay, put the column inside a one item list. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Rows already checked are returned. |

## Example prompts

- "Are these 20 job postings still open, and how old is each one?"
- "Which of my target accounts' Greenhouse postings closed since last week?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `posting-check`, one posting checked, live or closed | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `apify-actor-start`, per run start | $0.002 | $0.002 | $0.002 | $0.002 |

Unsupported URLs, a board that does not exist, a refused request, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-job-posting-liveness-checker
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-job-posting-liveness-checker
- Publisher: Mamba Labs (mambalabsdev)
