---
name: fda-clearance-recall-monitor-mcp
description: "MCP server for FDA Clearance and Recall Monitor: 510(k), PMA, and recalls from openFDA. Use when you want an AI agent to call the Fda Clearance Recall Monitor MCP server (search_fda_clearances_recalls) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Fda Clearance Recall Monitor MCP"
  source: "https://github.com/mambalabsdev/mcp-fda-clearance-recall-monitor"
  npm: "@mambalabsdev/mcp-fda-clearance-recall-monitor"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Fda Clearance Recall Monitor MCP

## What this does

Takes company names, FDA device product codes, or a date range and returns matching 510(k) clearances, PMA approvals, and device, drug, and food recalls from openFDA, newest first.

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
    "mamba-fda-clearance-recall-monitor": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-fda-clearance-recall-monitor"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_fda_clearances_recalls`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `companies` | array | no | Company names to search as the 510(k) or PMA applicant and as the recalling firm, for example Medtronic or Pfizer. Legal form words such as Inc are dropped, and the rest is matched as a phrase, so Medtronic also finds Medtronic Navigation. In Clay, put the column inside a one item list. |
| `product_codes` | array | no | FDA device product codes (three letters, for example DQY or HAW). Apply to 510(k) clearances and PMA approvals only. |
| `datasets` | array | no | Which openFDA datasets to read: 510k, pma, device_recall, drug_recall, food_recall. Empty reads all five. |
| `date_from` | string | no | Optional date, YYYY-MM-DD. Keeps records on or after it: the decision date for 510(k) and PMA, the enforcement report date for recalls. With no company and no product code, a date range alone reads every record in it. |
| `date_to` | string | no | Optional date, YYYY-MM-DD. Keeps records on or before it. |
| `recall_classes` | array | no | Recall classes to keep on recall datasets: I (most serious), II, III. Empty keeps all three. |
| `max_records_per_source` | number | no | Most record rows for each company, product code, or date range on each dataset, 1 to 25000. Default 100. |
| `dedupe` | boolean | no | true (default) returns each record once per run, even when two inputs find it. Repeats are not charged. |
| `api_key` | string | no | Optional. Your own free openFDA API key from open.fda.gov. Without a key, openFDA allows 1,000 requests a day per address; with one, 120,000 a day. Never stored or logged. |
| `max_charge_usd` | number | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |

## Example prompts

- "List Medtronic's 510(k) clearances decided since 2026-01-01."
- "Find Class I drug recalls reported in October 2026."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `record-row`, one FDA record | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.004 | $0.004 | $0.004 | $0.004 |

Repeats, inputs with no match, summaries, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-fda-clearance-recall-monitor
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-fda-clearance-recall-monitor
- Publisher: Mamba Labs (mambalabsdev)
