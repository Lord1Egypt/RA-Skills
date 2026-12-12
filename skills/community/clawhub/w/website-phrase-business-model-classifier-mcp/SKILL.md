---
name: website-phrase-business-model-classifier-mcp
description: "MCP server for Website Phrase and Business Model Classifier. Classify company websites as B2B or B2C, SaaS, online store, agency, manufacturer, wholesaler, distributor, or marketplace, and match your own phrases, with quoted evidence from each site. Runs. Use when you want an AI agent to call the Website Phrase Business Model Classifier MCP server (classify_website) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Website Phrase Business Model Classifier MCP"
  source: "https://github.com/mambalabsdev/mcp-website-phrase-business-model-classifier"
  npm: "@mambalabsdev/mcp-website-phrase-business-model-classifier"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Website Phrase Business Model Classifier MCP

## What this does

The rules are fixed and written out, not a language model, so the same pages always give the same answer. A site that does not say enough comes back `unknown`. A hit inside a negation ("we are not an agency") never counts. Unreachable, blocked, robots.txt disallowed, and empty sites come back free with a `row_status` saying so. All of the work runs on Apify. This package is a thin client that starts the actor run, waits for it, and hands back the dataset rows.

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
    "mamba-website-phrase-business-model-classifier": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-website-phrase-business-model-classifier"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `classify_website`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults. Numbers are sent as strings.

| Input | Type | Description |
|---|---|---|
| `domains` | array | Company domains, up to 500 |
| `domain` | string | One domain |
| `phrases` | array | Your buyer phrases, up to 25 |
| `categories` | array | Any of saas, ecommerce, agency, manufacturer, wholesaler, distributor, marketplace; empty means all |
| `max_pages` | string | Pages per site, 1 to 10. Default 6 |
| `max_charge_usd` | string | Optional cost cap for the run |
| `proxy_mode` | string | auto (default) or direct |

## Example prompts

- "Which of these 40 domains are agencies, and which of them say they are a Clay agency?"
- "Split this store list into B2B and B2C and show me the evidence for each."
- "Do any of these suppliers say they do private label?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `domain-classified`, per domain read and classified | $0.0045 | $0.004275 | $0.00405 | $0.003825 |
| `apify-actor-start`, per run start | $0.0005 | $0.0005 | $0.0005 | $0.0005 |

Unreachable, blocked, robots.txt disallowed, empty, and error rows are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-website-phrase-business-model-classifier
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-website-phrase-business-model-classifier
- Publisher: Mamba Labs (mambalabsdev)
