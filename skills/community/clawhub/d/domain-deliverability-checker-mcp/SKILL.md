---
name: domain-deliverability-checker-mcp
description: "MCP server for the Mamba Labs Domain Deliverability Checker actor on Apify. Audit a domain's email deliverability: SPF, DKIM, DMARC, MX, mail provider, catch-all, blacklist, domain age, and a 0 to 100 health score. Clay-ready output. Use when you want an AI agent to call the Domain Deliverability Checker (B1) MCP server (check_domain_deliverability) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Domain Deliverability Checker (B1) MCP"
  source: "https://github.com/mambalabsdev/mcp-domain-deliverability-checker"
  npm: "@mambalabsdev/mcp-domain-deliverability-checker"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Domain Deliverability Checker (B1) MCP

## What this does

This server gives an AI client one tool:

- `check_domain_deliverability`: audit one domain or a list of domains for SPF, DKIM, DMARC, MX, mail provider, DNS blacklist status, catch-all, domain age, and a 0 to 100 deliverability score. Results are cached for 24 hours per domain. It reads public DNS only, sends no email, and does not verify individual mailboxes.

All of the work runs on Apify. This package is a thin client that routes the tool call to the actor and hands back the result.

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
    "mamba-domain-deliverability-checker": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-domain-deliverability-checker"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `check_domain_deliverability`.

## Inputs

`check_domain_deliverability`:

- `domain` (string): bare domain to audit, e.g. stripe.com. Provide this or `domains`.
- `domains` (array): list of bare domains for batch processing. Takes precedence over `domain`.
- `batchSize` (integer): how many domains from the list are audited at the same time. 1 to 10. Default 5.
- `skipCache` (boolean): ignore the 24 hour result cache and audit again now, for example right after a DNS change. Default false.
- `attempt_catch_all` (boolean): run the SMTP catch-all probe. Off by default; the Apify platform blocks port 25, so it returns unknown there.

## Example prompts

- "Check the email deliverability of stripe.com."
- "Does github.com have SPF, DKIM, and DMARC set up, and what is its DMARC policy?"
- "Audit these domains for deliverability: stripe.com, notion.so, figma.com."
- "Is acme.com on any DNS blacklist, and what is its mail provider?"

## Pricing

Domain Deliverability Checker is pay per event on Apify.

| Event | Price | Fires when |
| --- | ---: | --- |
| `apify-actor-start` | $0.00005 | Once per run, on start, one event per GB of memory (minimum one). Apify's start event. |
| `apify-default-dataset-item` | $0.005 (FREE tier), down to $0.00425 on GOLD and above | Once per row written to the dataset. |
| `max_charge_usd` | number | Optional cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. |

The tool starts the actor run and polls it to a finished status, so a long run is not cut off at 300 seconds. A run that does not succeed comes back as an error with its run ID and status.

## Source

- Repository: https://github.com/mambalabsdev/mcp-domain-deliverability-checker
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-domain-deliverability-checker
- Publisher: Mamba Labs (mambalabsdev)
