---
name: outbound-infrastructure-fingerprint-mcp
description: "MCP server for the Mamba Labs Outbound Infrastructure Fingerprint actor on Apify. Give it a company domain and it returns whether that company runs cold email outbound, on what stack, and the lookalike sending domains behind it. Clay-ready JSON. Use when you want an AI agent to call the Outbound Infrastructure Fingerprint MCP server (fingerprint_outbound_infrastructure) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Outbound Infrastructure Fingerprint MCP"
  source: "https://github.com/mambalabsdev/mcp-outbound-infrastructure-fingerprint"
  npm: "@mambalabsdev/mcp-outbound-infrastructure-fingerprint"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Outbound Infrastructure Fingerprint MCP

## What this does

MCP server for the Mamba Labs [Outbound Stack Detector](https://apify.com/mambalabs/outbound-infrastructure-fingerprint) actor on Apify.

Give it a company domain. It tells your agent whether that company runs cold email outbound, and on what stack.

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
    "mamba-outbound-infrastructure-fingerprint": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-outbound-infrastructure-fingerprint"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `fingerprint_outbound_infrastructure`.

## Inputs

### `fingerprint_outbound_infrastructure`

| Input | Type | Notes |
|---|---|---|
| `domain` | string | One company domain. |
| `domains` | string[] | Batch. Takes precedence over `domain`. |
| `scan_sending_domains` | boolean | Default true. The strongest signal and the slowest step. |
| `sending_domain_depth` | `deep` \| `standard` | Default `deep` (.com .co .io .net .org). |
| `check_deliverability` | boolean | Default false. Adds a separately billed blacklist check and health score. |
| `skipCache` | boolean | Ignore the 7 day result cache. |
| `max_sending_domain_probes` | integer | 10 to 300, default 80. Cap on candidate sending domains probed per company. |
| `request_timeout_ms` | integer | 3000 to 20000, default 9000. Per HTTP request timeout. |
| `dns_timeout_ms` | integer | 1000 to 15000, default 4000. Per DNS lookup timeout. |
| `max_charge_usd` | number | Optional spending cap for this call, in USD. The actor stops before any charge that would take the run past this amount and keeps every row already charged. |

Returns a flat row per domain: `runs_outbound` (`program`, `light`, `none`, `unknown`), `confidence`, `sending_domains[]`, `registration_clusters[]`, `sending_platforms[]`, `inbox_provider`, `warmup_detected`, `infrastructure_vendors[]`, `spf_status`, `dkim_status`, `dmarc_policy`, and an `evidence[]` array of quotable strings.

## Pricing

You pay per event on Apify, billed to your own Apify account. Prices from the live pricing record, read 2026-11-29:

| Event | Price per event (USD) | Fires when |
| --- | --- | --- |
| `actor-start` | $0.00005 | Charged once when the run starts. |
| `domain-analyzed` | $0.0025 on the Free plan, down to $0.002125 on higher Apify plans | Charged once per domain analyzed. Domains that return no outbound signals, or that do not resolve, still count as analyzed and are charged. |

The [actor's Apify page](https://apify.com/mambalabs/outbound-infrastructure-fingerprint) carries the current prices. Running this server consumes Apify credits.

## Source

- Repository: https://github.com/mambalabsdev/mcp-outbound-infrastructure-fingerprint
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-outbound-infrastructure-fingerprint
- Publisher: Mamba Labs (mambalabsdev)
