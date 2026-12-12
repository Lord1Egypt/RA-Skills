---
name: personal-email-to-company-resolver-mcp
description: "MCP server for Personal Email to Company Resolver. Find the likely employer behind a Gmail, Outlook, or other free mail signup, with a confidence and the public evidence, from Gravatar, signed GitHub commits, and LinkedIn results. Runs on Apify. Clay-read. Use when you want an AI agent to call the Personal Email to Company Resolver MCP server (resolve_personal_email_employer) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Personal Email to Company Resolver MCP"
  source: "https://github.com/mambalabsdev/mcp-personal-email-to-company-resolver"
  npm: "@mambalabsdev/mcp-personal-email-to-company-resolver"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Personal Email to Company Resolver MCP

## What this does

- `match_status` is `resolved` (employer at 0.75 or more, billed), `weak`, `name_only`, `corporate_email`, `not_found`, `invalid_email`, or `blocked`, and only `resolved` is billed.
- `employer_source` says where the employer came from: `gravatar`, `github`, `web_result`, `linkedin_headline`, or `email_domain`. `evidence_urls` lists the public pages.
- The LinkedIn step raises the confidence when a LinkedIn result shows the employer as current and lowers it when it shows it as former.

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
    "mamba-personal-email-to-company-resolver": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-personal-email-to-company-resolver"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `resolve_personal_email_employer`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults.

| Input | Type | Description |
|---|---|---|
| `email` | string | One address |
| `emails` | array | Up to 300 addresses |
| `github_token` | string | Optional, your own free GitHub token |
| `search_web` | string | true adds one exact Google search per address left without an employer. Default false |
| `use_linkedin_resolver` | string | true (default) runs Person LinkedIn URL Resolver from your account, billed at its own price |
| `country` | string | Google country code. Default us |
| `max_charge_usd` | string | Optional cost cap for the run |

## Example prompts

- "These ten signups used Gmail addresses. Which companies do they work at?"
- "Find the employer behind this Outlook address and show me the evidence."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `email-resolved`, per address with an employer at 0.75 or more | $0.025 | $0.02375 | $0.0225 | $0.02125 |
| `apify-actor-start`, per run start | $0.0005 | $0.0005 | $0.0005 | $0.0005 |

Every other row is free. With `use_linkedin_resolver` on, Person LinkedIn URL Resolver bills its own events on top: $0.035 per person sent to it, found or not, plus $0.0005 per run on the free plan.

## Source

- Repository: https://github.com/mambalabsdev/mcp-personal-email-to-company-resolver
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-personal-email-to-company-resolver
- Publisher: Mamba Labs (mambalabsdev)
