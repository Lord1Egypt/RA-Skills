---
name: form-5500-benefit-plans-mcp
description: "MCP server for Form 5500 Employee Benefit Plans. DOL 401(k) and health plan filings by employer, EIN, or state, with insurers, brokers, and service providers. Runs on Apify. Use when you want an AI agent to call the Form 5500 Benefit Plans MCP server (find_form_5500_benefit_plans) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Form 5500 Benefit Plans MCP"
  source: "https://github.com/mambalabsdev/mcp-form-5500-benefit-plans"
  npm: "@mambalabsdev/mcp-form-5500-benefit-plans"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Form 5500 Benefit Plans MCP

## What this does

Give employer names, EINs, or states and the plan years you want. The actor downloads the U.S. Department of Labor Form 5500 datasets for each year, keeps the filings that match, and joins the insurers, brokers, service providers, and assets from the schedule files. It returns one row per plan filing, largest plans first.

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
    "mamba-form-5500-benefit-plans": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-form-5500-benefit-plans"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_form_5500_benefit_plans`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `employers` | array | no | Plan sponsor names, one per line, for example Starbucks or Acme, Inc. Matching is on whole words of the sponsor name or DBA name, so "Starbucks" matches "STARBUCKS CORPORATION". Company suffixes such as Inc, LLC, and Corp are ignored. Up to 200. |
| `eins` | array | no | Sponsor Employer Identification Numbers, 9 digits, with or without the dash. An EIN matches every plan the employer files. |
| `states` | array | no | Two letter U.S. state codes of the sponsor's mailing or location address. With employer names or EINs they narrow the match; on their own they return every plan in those states, largest first, up to max_results. |
| `plan_years` | array | no | Plan years to read, from 2019. Default: the year before last, the latest year DOL has mostly complete (filings are due up to 9.5 months after the plan year ends). Up to 5 years; each year is one dataset read. |
| `plan_kind` | string | no | any (default), pension (401(k), 403(b), profit sharing, defined benefit), or welfare (health, dental, vision, life, disability). |
| `min_participants` | number | no | Only plans with at least this many participants at the start of the plan year. Default 0. |
| `include_schedules` | boolean | no | yes (default): join Schedule A (insurers, insured persons, broker commissions and names), Schedule C (service providers and their pay), and Schedule H or I (assets and contributions) to each large plan filing. no: the Form 5500 fields only. |
| `include_small_plans` | boolean | no | no (default): large plans and small plans that file the full Form 5500. yes: also read the Form 5500-SF file, which most plans under 100 participants file. It is a second, larger dataset read per year, charged as small-plan-year-read. |
| `max_results` | number | no | The most filing rows this run returns, across all years, largest plans first. Default 100, up to 5000. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "Which insurers and brokers does Starbucks use for its health plan?"
- "List 401(k) plans in Colorado with more than 500 participants."
- "Who is the recordkeeper on the Acme Inc 401(k) plan?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `filing`, one plan filing | $0.005 | $0.00475 | $0.0045 | $0.00425 |
| `year-read`, one plan year of the Form 5500 dataset read | $0.03 | $0.0285 | $0.027 | $0.0255 |
| `small-plan-year-read`, one plan year of the Form 5500-SF dataset read (only with include_small_plans) | $0.08 | $0.076 | $0.072 | $0.068 |
| `apify-actor-start`, per run start | $0.005 | $0.005 | $0.005 | $0.005 |

A plan year DOL has not published, a refused download, a charge limit, and refused input are free rows. A plan year read is charged once even when no filing matches. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-form-5500-benefit-plans
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-form-5500-benefit-plans
- Publisher: Mamba Labs (mambalabsdev)
