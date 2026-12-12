---
name: people-finder-mcp
description: "MCP server for the Mamba Labs People Finder & Email Verifier actor on Apify. Finds people at a company by role, seniority and department, and returns structured contact records with optional verified business email. Use when you want an AI agent to call the People Finder & Email Verifier MCP server (find_people_and_emails) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "People Finder & Email Verifier MCP"
  source: "https://github.com/mambalabsdev/mcp-people-finder"
  npm: "@mambalabsdev/mcp-people-finder"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# People Finder & Email Verifier MCP

## What this does

MCP server for the Mamba Labs [People Finder & Email Verifier](https://apify.com/mambalabs/people-finder) actor on Apify.

Give it a company domain, name or LinkedIn URL and it returns the people at that company who match your role, seniority and department filters, each as a structured contact record with an optional verified business email.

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
    "mamba-people-finder": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-people-finder"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_people_and_emails`.

## Inputs

### `find_people_and_emails`

Give it a company domain, name or LinkedIn URL and it returns the people at that company who match your role, seniority and department filters, each as a structured contact record with an optional verified business email.

| Input | Type | Required | Notes |
| --- | --- | --- | --- |
| `domain` | string | no | Bare domain without https:// or trailing slash. Example: stripe.com |
| `company_name` | string | no | Used when no domain is available, or as a disambiguation hint alongside a domain. |
| `linkedin_company_url` | string | no | Example: https://www.linkedin.com/company/stripe. Skips internal company resolution when provided. |
| `domains` | array | no | Optional list of bare domains. Takes precedence over the single domain field. Each domain is searched independently and every output row echoes its source domain. |
| `targetCount` | integer | no | Maximum people to return per company. Billing is per person actually returned, so a lower number is a hard cost cap. Default: 5. |
| `jobTitles` | array | no | Case-insensitive substring match against the person's current title. Any match qualifies. Leave empty for no title filter. Example: VP Sales, Head of Growth |
| `excludeJobTitles` | array | no | Case-insensitive substring match. A person matching any of these is dropped even if they matched an include. Example: intern, assistant, former |
| `seniority` | array | no | Filter to these normalized seniority levels. Leave empty for all. |
| `departments` | array | no | Filter to these normalized departments. Leave empty for all. |
| `countries` | array | no | ISO 3166-1 alpha-2 codes. Filters to people located in these countries. Example: US, GB, NL |
| `includeEmails` | boolean | no | Discover a business email for each person found, using your Icypeas and/or Prospeo keys. Billed only when an email is actually returned. Turn off to build an org map cheaply. Default: true. |
| `verifyEmails` | boolean | no | Check deliverability of each email found with BounceBan, including mailboxes behind catch-all domains. Requires a BounceBan key. Default: true. |
| `verifyPosition` | boolean | no | Check that the person still holds the returned title at the target company, and report the reasoning. Reduces bounced outreach to people who have moved on. Default: false. |
| `suppressLinkedInUrls` | array | no | LinkedIn profile URLs to exclude from results. Use to suppress already-contacted prospects or honor data subject removal requests. |
| `batchSize` | integer | no | How many companies to search concurrently in batch mode. Default 5, maximum 10. Default: 5. |
| `skipCache` | boolean | no | Results are cached for 7 days and reused on repeat lookups. Set true to force a fresh search. Default: false. |
| `serpApiKey` | string | no | Serper.dev API key. Unlocks the search layer, which is the highest-coverage source of LinkedIn profile URLs. Without it this actor falls back to company website parsing only, which returns far fewer people. Get a key at https://serper.dev. You are billed by Serper for searches; this actor does not mark them up. |
| `prospeoApiKey` | string | no | Second provider in the email waterfall. Used only for people the first provider could not resolve. Get a key at https://prospeo.io. Billed to you by Prospeo; this actor does not mark it up. |
| `bounceBanApiKey` | string | no | Email verification. Checks every discovered address once, including mailboxes behind catch-all domains. Get a key at https://bounceban.com. Billed to you by BounceBan; this actor does not mark it up. |
| `icypeasApiKey` | string | no | Optional. Only used for the licensed-database fallback layer, which runs when the company website and public search results do not yield enough people. Leave empty to skip that layer entirely; the run still succeeds and reports any shortfall in the summary. |
| `claudeApiKey` | string | no | Optional. Only used to classify job titles that the built-in rule table cannot place into a seniority and department. One batched call per run, never per person. Leave empty to leave those two fields null on the affected rows. |
| `max_charge_usd` | number | no | Optional spending cap for this call, in USD. The actor stops before any charge that would take the run past this amount and keeps every row already charged. |

## What it does and does not do

It is a thin client for the Apify actor. It passes your input through and returns the actor's output unchanged. Every behavior described above lives in the actor, not here.

Errors are surfaced, never swallowed. An invalid input, an invalid token, an exhausted balance, a timeout, or a run that returns anything other than a dataset all come back as an explicit tool error rather than as an empty result.

## Source

- Repository: https://github.com/mambalabsdev/mcp-people-finder
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-people-finder
- Publisher: Mamba Labs (mambalabsdev)
