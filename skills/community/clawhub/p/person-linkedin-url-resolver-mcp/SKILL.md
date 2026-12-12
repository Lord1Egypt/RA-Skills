---
name: person-linkedin-url-resolver-mcp
description: "MCP server for Person LinkedIn URL Resolver. Find a person's LinkedIn profile URL from their name and company, with a match confidence and a current or former employer flag, read from Google result pages. Never opens LinkedIn. Runs on Apify. Clay-ready ou. Use when you want an AI agent to call the Person Linkedin URL Resolver MCP server (resolve_person_linkedin_url) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Person Linkedin URL Resolver MCP"
  source: "https://github.com/mambalabsdev/mcp-person-linkedin-url-resolver"
  npm: "@mambalabsdev/mcp-person-linkedin-url-resolver"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Person Linkedin URL Resolver MCP

## What this does

- `match_status` is `found` at a confidence of 0.8 or more with a clear lead over every other profile, `ambiguous` (the likely URL), `not_found`, or `blocked`.
- `company_match` says whether the company is `current` (headline or a present role), `former` (marked prev, ex, or former), or only `mentioned`.
- Posts, articles, and directory pages are dropped; only `/in/` profile URLs are returned.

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
    "mamba-person-linkedin-url-resolver": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-person-linkedin-url-resolver"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `resolve_person_linkedin_url`.

## Inputs

Every buyer facing input of the actor, unchanged. Omitted inputs take the actor's own defaults.

| Input | Type | Description |
|---|---|---|
| `full_name` | string | First and last name |
| `company_domain` | string | The company domain; give this or `company_name` |
| `company_name` | string | Optional company name |
| `job_title` | string | Optional; a small boost when the headline agrees |
| `location` | string | Optional; a small boost when the snippet agrees |
| `keywords` | string | Optional extra query words |
| `persons` | array | Up to 500 lines as `Full Name \| company.com \| job title` |
| `country` | string | Google country code. Default us |
| `allow_name_only` | string | true searches without a company; never `found` |
| `max_charge_usd` | string | Optional cost cap for the run |

## Example prompts

- "Find the LinkedIn profile of Armon Dadgar at hashicorp.com."
- "Here are 20 names and company domains from my CRM. Find each LinkedIn URL and tell me which ones are certain."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `person-searched`, per input person | $0.035 | $0.03325 | $0.0315 | $0.02975 |
| `apify-actor-start`, per run start | $0.0005 | $0.0005 | $0.0005 | $0.0005 |

`found`, `ambiguous`, and `not_found` rows each cost one `person-searched`. `blocked` and `error` rows are free. The actor reads at most 2 Google result pages per person.

## Source

- Repository: https://github.com/mambalabsdev/mcp-person-linkedin-url-resolver
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-person-linkedin-url-resolver
- Publisher: Mamba Labs (mambalabsdev)
