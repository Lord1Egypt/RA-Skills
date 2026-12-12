---
name: perplexity-answer-reader-mcp
description: "MCP server for Perplexity Answer Reader. Ask Perplexity on your own API key and get answers with cited sources. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Perplexity Answer Reader MCP server (ask_perplexity_with_sources) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Perplexity Answer Reader MCP"
  source: "https://github.com/mambalabsdev/mcp-perplexity-answer-reader"
  npm: "@mambalabsdev/mcp-perplexity-answer-reader"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Perplexity Answer Reader MCP

## What this does

Give questions and your own Perplexity API key. The actor asks each question through Perplexity's Agent API with web search on and returns one row per answer: the answer text, every source Perplexity found with which ones the answer cites, the cited domains in order, and the searches it ran. Name a brand and each row also says whether the answer names it, cites its domain, and at what position. You pay Perplexity directly and this actor per completed answer.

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
    "mamba-perplexity-answer-reader": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-perplexity-answer-reader"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `ask_perplexity_with_sources`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `prompts` | array | no | The questions to ask Perplexity, one per line. Each is sent as written. As text, one prompt per line; a comma does not split a prompt. |
| `api_key` | string | no | Your own Perplexity API key, from console.perplexity.ai. It is sent only to api.perplexity.ai and is never stored, logged, or written to a row. With no key, the run checks up to 3 prompts for free and asks nothing. |
| `effort` | string | no | Perplexity's Agent API effort level: fast (default; quick answers with numbered citations), low, medium, or high. Higher levels search more and cost more on your Perplexity bill. Ignored when you name a model. |
| `model` | string | no | Optional. An Agent API model ID, for example perplexity/sonar or openai/gpt-5.6-sol. When set, the actor asks that model with Perplexity's web search tool on instead of using an effort level. |
| `brand` | string | no | Optional. A brand name, a domain, or both as Name/domain.com. Each row then says whether the answer names the brand and cites its domain, and at what position. |
| `competitors` | array | no | Optional. Competitor names or Name/domain.com, one per line. Used for the brand mention rank and the competitors named column. |
| `samples_per_prompt` | number | no | How many times to ask each prompt, 1 to 5 (default 1). Answers change between calls, so more samples give a steadier read. Each sample is one Perplexity call and one charged answer. |
| `search_domain_filter` | array | no | Optional. Domains for Perplexity's web search to use, or to skip with a leading minus, for example -pinterest.com. Up to 20. |
| `search_recency_filter` | string | no | Optional. Limit web search results to the last hour, day, week, month, or year. |
| `country` | string | no | Optional. Two letter country code, for example US or DE. Perplexity uses it as the searcher's location. |
| `concurrency` | number | no | How many prompts to ask at the same time, 1 to 10 (default 3). Lower it if your Perplexity account hits its rate limit. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. It does not cap your Perplexity bill. |

## Example prompts

- "Ask Perplexity these 10 buyer questions on my key and tell me which answers cite hubspot.com."
- "Ask the same question 5 times and list every domain Perplexity cites."
- "What sources does Perplexity use to answer questions about project management tools?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `answer-row`, one completed answer with its sources | $0.01 | $0.0095 | $0.009 | $0.0085 |
| `apify-actor-start`, per run start | $0.002 | $0.002 | $0.002 | $0.002 |

Refused, failed, and unfinished answers, check rows with no key, and refused input are free. Mamba Labs pays the platform costs of the run. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-perplexity-answer-reader
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-perplexity-answer-reader
- Publisher: Mamba Labs (mambalabsdev)
