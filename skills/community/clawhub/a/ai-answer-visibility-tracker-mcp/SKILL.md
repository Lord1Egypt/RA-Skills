---
name: ai-answer-visibility-tracker-mcp
description: "MCP server for AI Answer Visibility Tracker. Check whether Google AI Overviews, ChatGPT, Claude, Perplexity, and Gemini name and cite a brand for the questions buyers ask: sample rows, named and cited rates per question, competitor rates, cited sources. R. Use when you want an AI agent to call the AI Answer Visibility Tracker MCP server (track_ai_answer_visibility) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "AI Answer Visibility Tracker MCP"
  source: "https://github.com/mambalabsdev/mcp-ai-answer-visibility-tracker"
  npm: "@mambalabsdev/mcp-ai-answer-visibility-tracker"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# AI Answer Visibility Tracker MCP

## What this does

- **Sample rows**: one row per answer, with `brand_named`, `brand_cited`, `first_mention_rank`, `competitors_named`, `competitors_cited`, `cited_domains`, and an answer excerpt.
- **Rates rows**: one `question_summary` row per question and engine, with `brand_named_rate`, `brand_cited_rate`, a 95 percent range for the named rate, the top cited domains, and each competitor's rates. One free `brand_summary` row per engine covers all questions.
- **Google AI Overviews with no key**: `shown`, `not_shown` (no overview on the page), or `deferred` (Google writes the overview live and loads it after the page; free and left out of the rates).

Bad input returns one free row whose `error_reason` starts with `input_invalid:`.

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
    "mamba-ai-answer-visibility-tracker": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-ai-answer-visibility-tracker"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `track_ai_answer_visibility`.

## Inputs

Every buyer facing input of the actor except the four engine keys, which come from the server environment so they never pass through the conversation. Omitted inputs take the actor's own defaults. Numbers and booleans are sent as strings.

| Input | Type | Description |
|---|---|---|
| `brand_name` | string | Required. The brand to look for, as people write it. Matched as a whole word, any case |
| `questions` | array | Required. 1 to 50 questions buyers ask |
| `brand_domain` | string | The brand domain, such as hubspot.com. A cited page on it, or on a subdomain, counts as cited |
| `engines` | array | Any of google_ai_overview, openai, anthropic, perplexity, gemini. Default google_ai_overview |
| `samples` | string | Asks per question per engine, 1 to 10. Default 3 |
| `competitors` | array | Up to 20, as a name, a domain, or name\|domain |
| `brand_aliases` | array | Other ways answers write the brand |
| `country`, `language` | string | For Google. Default us, en |
| `include_answer_text` | string | true (default) or false |
| `openai_model`, `anthropic_model`, `perplexity_model`, `gemini_model` | string | Defaults gpt-5-mini, claude-sonnet-5-5, sonar, gemini-2.5-flash |
| `max_charge_usd` | string | Optional. The run stops before it would charge more than this |

## Example prompts

- "Does Google's AI Overview mention HubSpot for best crm for small business? Ask 3 times."
- "For these 10 questions, how often do AI answers name Attio, and how often do they name HubSpot and Pipedrive?"
- "Which sites do AI Overviews cite most for best wiki tool for a remote team?"

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `ai-overview-sample`, one Google result page read for one question | $0.0316 | $0.03002 | $0.02844 | $0.02686 |
| `answer-sample`, one answer from ChatGPT, Claude, Perplexity, or Gemini on your own key | $0.009 | $0.00855 | $0.0081 | $0.00765 |
| `question-summary`, one rates row per question and engine | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `apify-actor-start`, per run start | $0.001082 | $0.001082 | $0.001082 | $0.001082 |

Deferred Google samples, blocked pages, engine errors, the brand rates rows, and refused input are free.

## Source

- Repository: https://github.com/mambalabsdev/mcp-ai-answer-visibility-tracker
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-ai-answer-visibility-tracker
- Publisher: Mamba Labs (mambalabsdev)
