---
name: clinical-trials-sponsor-pipeline-mcp
description: "MCP server for Clinical Trials Sponsor Pipeline: ClinicalTrials.gov trials by sponsor, condition, or drug. Use when you want an AI agent to call the Clinical Trials Sponsor Pipeline MCP server (search_clinical_trials_by_sponsor) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Clinical Trials Sponsor Pipeline MCP"
  source: "https://github.com/mambalabsdev/mcp-clinical-trials-sponsor-pipeline"
  npm: "@mambalabsdev/mcp-clinical-trials-sponsor-pipeline"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Clinical Trials Sponsor Pipeline MCP

## What this does

Takes sponsor names, conditions, or interventions and returns matching trials from the official ClinicalTrials.gov API, most recently updated first, with phase, status, enrollment, dates, and site countries.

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
    "mamba-clinical-trials-sponsor-pipeline": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-clinical-trials-sponsor-pipeline"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_clinical_trials_by_sponsor`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `sponsors` | array | no | Sponsor or collaborator names as registered, for example Pfizer or ModernaTX, Inc. Each name is one search across lead sponsors and collaborators. The registry matches whole words, so ModernaTX finds trials that Moderna does not; try the registered name. In Clay, put the column inside a one item list. |
| `conditions` | array | no | Conditions or diseases, for example obesity or non-small cell lung cancer. With sponsors, they narrow each sponsor search (any of them matches). Without sponsors, each condition is its own search. |
| `interventions` | array | no | Drugs, devices, or other interventions, for example semaglutide. With sponsors or conditions, they narrow each search. With neither, each intervention is its own search. |
| `phases` | array | no | Keep trials in any of these phases: EARLY_PHASE1, PHASE1, PHASE2, PHASE3, PHASE4, NA. 1, 2, 3, and 4 also work. Empty keeps every phase. |
| `statuses` | array | no | Keep trials with any of these statuses, for example RECRUITING, NOT_YET_RECRUITING, ACTIVE_NOT_RECRUITING, COMPLETED, TERMINATED, WITHDRAWN, SUSPENDED. Empty keeps every status. |
| `start_date_from` | string | no | Optional date, YYYY-MM-DD. Keeps trials that start on or after it. |
| `start_date_to` | string | no | Optional date, YYYY-MM-DD. Keeps trials that start on or before it. |
| `updated_since` | string | no | Optional date, YYYY-MM-DD. Keeps trials whose last update was posted on or after it, for a weekly pipeline check. |
| `lead_sponsor_only` | boolean | no | false (default) searches lead sponsors and collaborators. true keeps trials where the name is the lead sponsor. |
| `max_trials_per_source` | number | no | Most trial rows for each sponsor, condition, or intervention, 1 to 10000. Default 100. |
| `dedupe` | boolean | no | true (default) returns each trial once per run, even when two searches find it. Repeats are not charged. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "List Pfizer's recruiting Phase 3 trials."
- "Which obesity trials testing semaglutide were updated since 2026-11-01?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `trial-row`, one trial | $0.004 | $0.0038 | $0.0036 | $0.0034 |
| `apify-actor-start`, per run start | $0.004 | $0.004 | $0.004 | $0.004 |

Repeats, searches with no match, summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-clinical-trials-sponsor-pipeline
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-clinical-trials-sponsor-pipeline
- Publisher: Mamba Labs (mambalabsdev)
