---
name: company-identity-resolver-mcp
description: "MCP server for the Mamba Labs Company Identity Resolver actor on Apify. Resolve any combination of company name, domain, or LinkedIn URL into one canonical identity tuple with per-field and overall confidence scores, returned as flat Clay-ready JSON. Use when you want an AI agent to call the Company Identity Resolver (B3) MCP server (resolve_company_identity) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Company Identity Resolver (B3) MCP"
  source: "https://github.com/mambalabsdev/mcp-company-identity-resolver"
  npm: "@mambalabsdev/mcp-company-identity-resolver"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Company Identity Resolver (B3) MCP

## What this does

This server gives an AI client one tool:

- `resolve_company_identity`: resolve any combination of company name, domain, or LinkedIn URL into the canonical name, primary domain, and LinkedIn company URL, each with a 0-100 confidence score plus an overall score and a match method. It cross-checks the inputs you give it, resolves the ones you do not, and flags conflicts (a domain and a LinkedIn slug that disagree) instead of merging them.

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
    "mamba-company-identity-resolver": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-company-identity-resolver"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `resolve_company_identity`.

## Inputs

`resolve_company_identity`:

- `company_name` (string): company name, e.g. Stripe. Provide at least one of `company_name`, `domain`, or `linkedin_url`.
- `domain` (string): bare company domain, e.g. stripe.com. The strongest canonical key when provided.
- `linkedin_url` (string): LinkedIn company URL (https://www.linkedin.com/company/stripe) or bare slug (stripe).
- `company_names` (array of strings): a list of company names resolved in one run, one row per company.
- `domains` (array of strings): a list of bare domains resolved in one run, one row per domain.
- `batchSize` (integer): how many companies from the lists are resolved at once.
- `skipCache` (boolean): force a fresh resolution and ignore the 7 day result cache.

Provide at least one of `company_name`, `domain`, `linkedin_url`, `company_names`, or `domains`.

The output is one flat row: the echoed inputs, the canonical `name`, `domain`, and `linkedin_url`, the overall `confidence_score`, the `match_method` (`exact_domain`, `search_resolved`, `linkedin_pattern`, `jsonld`, `conflict`, or `unresolved`), the per-field `domain_confidence`, `linkedin_confidence`, and `name_confidence`, a `resolved` boolean, and the run fields `degraded`, `degradation_reason`, and `run_date`. A list input returns one such row per company.

The tool starts the actor run and polls it to a finished status, so a long batch is not cut off at 300 seconds. A run that does not succeed comes back as an error with its run ID and status.

## Example prompts

- "Resolve the canonical identity for the company 'Stripe' and give me its domain and LinkedIn URL with confidence scores."
- "I have the domain notion.so; what is the canonical company name and LinkedIn URL?"
- "Do domain stripe.com and LinkedIn slug notion refer to the same company?"
- "Resolve the company at linkedin.com/company/gitlab-com into its domain and name."

## Pricing

Company Identity Resolver is pay per event on Apify.

| Event | Price | Fires when |
| --- | ---: | --- |
| `apify-actor-start` | $0.00005 | Once per run, on start, one event per GB of memory (minimum one). Apify's start event. |
| `apify-default-dataset-item` | $0.007 (FREE tier), down to $0.00595 on GOLD and above | Once per row written to the dataset. |
| `max_charge_usd` | number | Optional cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. |

## Source

- Repository: https://github.com/mambalabsdev/mcp-company-identity-resolver
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-company-identity-resolver
- Publisher: Mamba Labs (mambalabsdev)
