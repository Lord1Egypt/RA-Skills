---
name: ai-tooling-detector-mcp
description: "MCP server for the Mamba Labs AI Tooling Detector actor on Apify. Give it a company domain and it returns whether the company only talks about AI, actually deploys AI tooling on its site, or charges for AI, with the evidence, as Clay-ready JSON. Use when you want an AI agent to call the AI Tooling Detector MCP server (detect_ai_tooling) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "AI Tooling Detector MCP"
  source: "https://github.com/mambalabsdev/mcp-ai-tooling-detector"
  npm: "@mambalabsdev/mcp-ai-tooling-detector"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# AI Tooling Detector MCP

## What this does

This server gives an AI client one tool:

- `detect_ai_tooling`: return an `ai_maturity` tier for a company domain, plus the evidence behind it.

The tier has four levels and each one needs its own class of evidence:

| Tier | What it means | What proves it |
|---|---|---|
| `commercialized` | The company charges for AI | AI credits, a token allowance, an AI add-on, an AI-named plan, or a per-outcome AI price on the pricing page |
| `deployed` | AI tooling is running on the site | An AI-native vendor, a direct inference endpoint, or an AI-capable platform backed by AI copy |
| `declared` | The company says AI, nothing observable | A validated llms.txt, AI crawler rules in robots.txt, or weighted marketing copy |
| `none` | No signal fired | Nothing |
| `max_charge_usd` | number | Optional cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. |

A domain sitting behind a bot challenge comes back with `blocked: true` at low confidence rather than as a confident no, so a challenged site is never mistaken for a company with no AI.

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
    "mamba-ai-tooling-detector": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-ai-tooling-detector"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `detect_ai_tooling`.

## Inputs

`detect_ai_tooling`

| Input | Type | Required | Description |
|---|---|---|---|
| `domain` | string | one of these | A single company domain, e.g. `intercom.com`. |
| `domains` | string[] | one of these | Batch mode. Takes precedence over `domain`. |
| `vendors` | array | no | Report only these AI vendors, one or more of the 52 fingerprinted tools (`sierra`, `decagon`, `intercom_fin`, `openai_api`, `anthropic_api`, `pinecone`, `langchain` and the rest). The site wide AI maturity read is never narrowed by this. Omit for every vendor. |
| `check_pricing` | boolean | no | Fetch and score the pricing page. Default true. Setting it false is faster but caps the result at `deployed`, because `commercialized` can only be proven on a pricing page. |
| `skipCache` | boolean | no | Force a fresh analysis and ignore the 7 day result cache. |
| `request_timeout_ms` | integer | no | Per-request timeout in milliseconds, 3000 to 20000. Default 9000. |
| `batchSize` | integer | no | Batch mode only: how many domains the actor analyzes at once, 1 to 10. Default 5. |

The tool reads public data and writes nothing, but every call starts a paid Apify run, so it is not marked read only.

The tool starts the actor run and polls it to a finished status, so a long run is not cut off at 300 seconds. The run is allowed 1,800 seconds. If it is still going two minutes after that, the call stops waiting and returns the run ID with a link to it in the Apify Console, where the results land when it finishes. A run that does not succeed comes back as an error with its run ID and status.

## Example prompts

- "Does intercom.com actually charge for AI, or do they just market it?"
- "Check notion.so, figma.com and berkshirehathaway.com for AI adoption and tell me which ones already pay for AI."
- "Which AI vendors are running on zendesk.com?"
- "Does cursor.com publish an llms.txt, and does their robots.txt block GPTBot?"

## Pricing

Price per event on the Apify FREE plan, from the live pricing record; paid Apify plans pay less per event.

| Event | Price (USD) |
| --- | --- |
| Actor start (`actor-start`) | 0.00005 |
| Domain analyzed (`domain-analyzed`) | 0.003 |

## Source

- Repository: https://github.com/mambalabsdev/mcp-ai-tooling-detector
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-ai-tooling-detector
- Publisher: Mamba Labs (mambalabsdev)
