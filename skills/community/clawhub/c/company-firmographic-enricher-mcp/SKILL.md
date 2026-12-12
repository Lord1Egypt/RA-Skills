---
name: company-firmographic-enricher-mcp
description: "MCP server for the Mamba Labs Company Firmographic Enricher actor on Apify. Turn a company domain into structured firmographics: employee band, industry, HQ, founded year, revenue estimate, logo and description, with provenance. Clay-ready. Use when you want an AI agent to call the Company Firmographic Enricher (B2) MCP server (enrich_company_firmographics) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Company Firmographic Enricher (B2) MCP"
  source: "https://github.com/mambalabsdev/mcp-company-firmographic-enricher"
  npm: "@mambalabsdev/mcp-company-firmographic-enricher"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Company Firmographic Enricher (B2) MCP

## What this does

This server gives an AI client one tool:

- `enrich_company_firmographics`: enrich a company domain into employee band, industry, HQ, founded year, revenue estimate, logo, and description, parsed from the company's schema.org/Organization JSON-LD and HTML meta tags. Every record includes a `source_signals` array and a `data_completeness` score.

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
    "mamba-company-firmographic-enricher": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-company-firmographic-enricher"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `enrich_company_firmographics`.

## Inputs

`enrich_company_firmographics`:

- `domain` (string): bare company domain to enrich, e.g. stripe.com. Provide this or `domains`.
- `company_name` (string): optional company name, used as a fallback label when the page does not expose one.
- `domains` (array): list of bare domains for batch processing. Takes precedence over `domain`.
- `batchSize` (number): domains enriched concurrently per wave in batch mode. Default 5, maximum 10.
- `skipCache` (boolean): force a fresh enrichment and ignore the 7 day result cache.
- `failOnMostlyEmpty` (boolean): by default the run ends FAILED when more than half the rows resolve no firmographic field, and this tool then returns an error. The rows are still saved, each with `resolution_status` and `empty_reason`. Set false to end the run SUCCEEDED and get the rows back. Default true.
- `max_charge_usd` (optional): a cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. Omit it to rely on the maximum cost per run set in Apify.

The tool starts the actor run and polls it to a finished status, so a long run is not cut off at 300 seconds. The run is allowed 1,800 seconds. If it is still going two minutes after that, the call stops waiting and returns the run ID with a link to it in the Apify Console, where the results land when it finishes. A run that does not succeed comes back as an error with its run ID and status.

## Example prompts

- "Enrich stripe.com: employees, industry, HQ, founded year, and revenue estimate."
- "What firmographics can you find for gitlab.com, and how complete is the data?"
- "Pull company firmographics for these domains: stripe.com, gitlab.com, notion.so."
- "Find the employee band and HQ location for acme.com."

## Pricing

Price per event on the Apify FREE plan, from the live pricing record; paid Apify plans pay less per event.

| Event | Price (USD) |
| --- | --- |
| Actor Start (`apify-actor-start`) | 0.00005 |
| Result (`result`) | 0.0035 |

## Source

- Repository: https://github.com/mambalabsdev/mcp-company-firmographic-enricher
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-company-firmographic-enricher
- Publisher: Mamba Labs (mambalabsdev)
