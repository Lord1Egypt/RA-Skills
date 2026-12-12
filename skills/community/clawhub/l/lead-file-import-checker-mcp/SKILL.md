---
name: lead-file-import-checker-mcp
description: "MCP server for Lead File Import Checker. Check a lead list before a CRM or sequencer import: duplicates, email syntax, free, role, and disposable addresses, MX, parked sites, company match. One verdict per row. Runs on Apify. Use when you want an AI agent to call the Lead File Import Checker MCP server (check_lead_file) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Lead File Import Checker MCP"
  source: "https://github.com/mambalabsdev/mcp-lead-file-import-checker"
  npm: "@mambalabsdev/mcp-lead-file-import-checker"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Lead File Import Checker MCP

## What this does

Checks per row: email syntax, duplicates (the way inboxes see them, so `Jane+x@Stripe.com` matches `jane@stripe.com`), free mail, role inboxes, disposable domains, DNS and MX for the email domain, one homepage read per company domain for live, parked, and company name checks, missing required fields, and stale dates. It does not verify mailboxes and never contacts a mail server. All of the work runs on Apify. This package is a thin client that starts the actor run, waits for it, and hands back the dataset rows.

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
    "mamba-lead-file-import-checker": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-lead-file-import-checker"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `check_lead_file`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers and yes or no options are sent as strings.

| Input | Type | Description |
|---|---|---|
| `rows` | array | Lead rows as objects, up to 50,000 |
| `csv_url` | string | A public CSV link, up to 50 MB |
| `dataset_id` | string | An Apify dataset ID |
| `column_map` | object | Which column holds each field |
| `required_fields` | array | Fields a row must have. Default email |
| `checks` | array | Which checks to run. Default all |
| `check_websites` | string | true (default) or false |
| `stale_days` | string | Days before a dated row is stale |
| `max_rows` | string | Default 5000, at most 50000 |
| `max_charge_usd` | string | Optional cost cap for the run |

## Example prompts

- "Check this lead CSV and give me only the rows marked import."
- "How many duplicates and role addresses are in this list?"
- "Which of these companies have a parked or dead website?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `row-checked`, per row of your file checked | $0.002 | $0.0019 | $0.0018 | $0.0017 |
| `apify-actor-start`, per run start | $0.001 | $0.001 | $0.001 | $0.001 |

Blank rows, rows over `max_rows`, and the one row a refused input writes are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-lead-file-import-checker
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-lead-file-import-checker
- Publisher: Mamba Labs (mambalabsdev)
