---
name: gtm-signals-aggregator-mcp
description: "GTM Signals Aggregator. Combines hiring and tech stack detection into one composite GTM score via Apify. Clay-ready output. Use when you want an AI agent to call the GTM Signals Aggregator MCP server (aggregate_gtm_signals) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "GTM Signals Aggregator MCP"
  source: "https://github.com/mambalabsdev/mcp-gtm-signals-aggregator"
  npm: "@mambalabsdev/mcp-gtm-signals-aggregator"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# GTM Signals Aggregator MCP

## What this does

Give it a company domain and it runs hiring-signal and tech-stack detection together, then returns a single composite GTM score, a recommended action, and an optional plain-English summary. One call, one row, ready to drop into Clay, a CRM, or an AI agent workflow. All of the analysis runs on Apify. This package is a thin client that calls the actor and hands back the result.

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
    "mamba-gtm-signals-aggregator": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-gtm-signals-aggregator"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `aggregate_gtm_signals`.

## Inputs

Every input the tool accepts, generated from the server's own tool list.

| Input | Type | Required | Description |
| --- | --- | --- | --- |
| `company_domain` | string | yes | Bare company domain without https:// and without a trailing slash. Example: stripe.com |
| `sources` | array of `hiring`, `tech_stack`, `funding`, `events`, `workplace` | no | Which signals to aggregate. Default ["hiring", "tech_stack"], which is what this actor has always run. Each extra source is one more sub actor run on the caller's own Apify account, so this is the cost dial as well as the depth dial. The composite score is normalized over the sources you selected, so a funding only run is scored on its own scale rather than capped by absent sources. |
| `include_summary` | boolean | no | Include a plain-English gtm_signal_summary field in the output. Defaults to the actor's default when omitted. |
| `explain_mode` | boolean | no | If true, gtm_signal_summary becomes a longer, more detailed explanation instead of a 1 to 2 sentence summary. |
| `max_charge_usd` | number | no | Optional spending cap for this call, in USD. The actor stops before any charge that would take the run past this amount and keeps every row already charged. |

## Example prompts

- "Give me the overall GTM signal score for stripe.com."
- "How strong a GTM target is openai.com? Aggregate their signals."
- "Score figma.com on hiring and tech stack, and explain why."
- "Pull the composite GTM signal for datadoghq.com with a summary."

## What it does and does not do

- It does one thing: one composite GTM score for one company per call, built from the sources you pick in `sources` (hiring, tech stack, funding, events, workplace).
- Each extra source is one more sub actor run on your own Apify account, so `sources` is both the depth dial and the cost dial.
- It does not return the underlying signals one by one. For those, call the single purpose servers, or install [@mambalabsdev/mcp-gtm-suite](https://www.npmjs.com/package/@mambalabsdev/mcp-gtm-suite), which carries this tool and twenty other account-intelligence tools in one server.
- It reads public company pages only. It writes nothing anywhere.

## Pricing

You pay per event on Apify, billed to your own Apify account. Prices from the live pricing record, read 2026-10-16:

| Event | Price per event (USD) | Fires when |
| --- | --- | --- |
| `apify-default-dataset-item` | $0.055 on the Free plan, down to $0.0385 on higher Apify plans | Single result in the default dataset. |
| `apify-actor-start` | $0.00005 | Charged when the Actor starts running. Number of events charged depends on Actor memory (one event per GB, minimum one event). |

The [actor's Apify page](https://apify.com/mambalabs/b2b-buying-signals-hiring-tech-stack-intent-for-clay) carries the current prices. Running this server consumes Apify credits.

## Source

- Repository: https://github.com/mambalabsdev/mcp-gtm-signals-aggregator
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-gtm-signals-aggregator
- Publisher: Mamba Labs (mambalabsdev)
