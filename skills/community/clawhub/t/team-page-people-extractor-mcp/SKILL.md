---
name: team-page-people-extractor-mcp
description: "MCP server for the Mamba Labs Team Page People Extractor actor on Apify. Returns the people a company publishes on its own team, leadership or about page, with names, titles and the source page. Use when you want an AI agent to call the Team Page People Extractor MCP server (extract_team_page_people) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Team Page People Extractor MCP"
  source: "https://github.com/mambalabsdev/mcp-team-page-people-extractor"
  npm: "@mambalabsdev/mcp-team-page-people-extractor"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Team Page People Extractor MCP

## What this does

MCP server for the Mamba Labs [Team Page People Extractor](https://apify.com/mambalabs/team-page-people-extractor) actor on Apify.

Give it a company domain and it returns the people that company publishes on its own team, leadership or about page: names, titles, and the page each one came from. Nothing here reads LinkedIn or any other profile network.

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
    "mamba-team-page-people-extractor": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-team-page-people-extractor"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `extract_team_page_people`.

## Inputs

### `extract_team_page_people`

Give it a company domain and it returns the people that company publishes on its own team, leadership or about page: names, titles, and the page each one came from. Nothing here reads LinkedIn or any other profile network.

| Input | Type | Required | Notes |
| --- | --- | --- | --- |
| `domain` | string | no | A single company domain, for example swishdata.com. Protocol and path are stripped. |
| `domains` | array | no | A list of company domains, one row per domain in one run. Use this or Domain; when both are set, this list wins. Each domain is billed as its own row. |
| `domains_dataset_id` | string | no | Optional. An Apify dataset whose items carry a domain, company_domain, website, or url field. When set, this replaces Domain and Domains (batch). Up to 10,000 domains, deduped. Each domain is billed as its own row. |
| `domains_csv_url` | string | no | Optional. A public link to a CSV file with a header row and a domain, company_domain, website, or url column. When set, this replaces Domain and Domains (batch), and adds to the dataset list if both are set. Up to 10,000 domains, deduped. |
| `output_grain` | enum | no | person returns one row per person, which is the default and what most Clay tables want. company returns one row per company with a people_json array plus the first five names and titles flattened into columns. |
| `seniority_filter` | enum | no | all keeps everyone the page published. executive keeps founders and C-level only. leadership adds VPs, directors and heads. |
| `max_people` | string | no | Sent as a string so Clay can map a column into it. Clamped to 1 to 200. People are ordered by seniority before the cap applies, and anything dropped is logged with the count. |
| `include_emails` | boolean | no | Off by default and you should probably leave it off. Across three domains that published an email on a team page we found one role mailbox, one placeholder in example content, and one literal user@domain.com template string. Not one was a real person's address. When on, emails come back on the COMPANY row only, never attached to a named person, because nothing on these pages proves which address belongs to whom. |
| `skipCache` | enum | no | false uses the 14 day result cache. true re-crawls the company from scratch. |
| `max_charge_usd` | number | no | Optional spending cap for this call, in USD. The actor stops before any charge that would take the run past this amount and keeps every row already charged. |

## What it does and does not do

It is a thin client for the Apify actor. It passes your input through and returns the actor's output unchanged. Every behavior described above lives in the actor, not here.

Errors are surfaced, never swallowed. An invalid input, an invalid token, an exhausted balance, a timeout, or a run that returns anything other than a dataset all come back as an explicit tool error rather than as an empty result.

## Source

- Repository: https://github.com/mambalabsdev/mcp-team-page-people-extractor
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-team-page-people-extractor
- Publisher: Mamba Labs (mambalabsdev)
