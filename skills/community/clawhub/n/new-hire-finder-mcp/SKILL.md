---
name: new-hire-finder-mcp
description: "MCP server for New Hire Finder. Find the people who started a role at a company in the last few months. Give a company domain, the titles you sell to, and a lookback window. Get one flat row per person: name, profile URL, title, start month, prior role, m. Use when you want an AI agent to call the New Hire Finder MCP server (find_new_hires) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "New Hire Finder MCP"
  source: "https://github.com/mambalabsdev/mcp-new-hire-finder"
  npm: "@mambalabsdev/mcp-new-hire-finder"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# New Hire Finder MCP

## What this does

Find people who started a role matching your titles at a company inside a lookback window. Give company_domain (or company_domains), target_titles, and lookback_months. Returns one flat, Clay-ready JSON row per person with name, profile URL, title, start month, prior role, move type (new hire, internal promotion, or announcement only), and source, plus one summary row per company that says whether anyone was found or why nothing could be looked up. Runs on your own Prospeo, Serper, SerpApi, or Exa keys passed as inputs, and on a people list you send; it never fetches LinkedIn and holds no key of its own. A run that does not succeed is returned as an error with its run ID. Read-only; requires an APIFY_TOKEN and consumes Apify credits per call.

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
    "mamba-new-hire-finder": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-new-hire-finder"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_new_hires`.

## Inputs

Every buyer facing input of the live actor, unchanged. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `company_domain` | string | no | One company domain, for example zapier.com. Use this or Company domains (batch); both are merged. |
| `company_domains` | array | no | A list of company domains. Each company gets its own summary row. |
| `company_name` | string | no | Optional, single company runs only. Leave empty and the name is read from the homepage. |
| `target_titles` | array | no | Title phrases to match, for example marketing, head of content, editor. A title matches when it contains every word of a phrase as a whole word. Also sent to Prospeo and web search as the title filter. |
| `seniority` | array | no | Optional. Keep only these seniority levels. |
| `departments` | array | no | Optional. Keep only these departments. |
| `exclude_titles` | array | no | Optional. Drop any title that contains one of these phrases, for example intern. |
| `expand_title_synonyms` | boolean | no | Also match a short synonym list (marketing also matches growth, brand, demand generation). Off by default, because every row is charged. |
| `lookback_months` | string | no | How many calendar months back to look, including this month. 1 to 24, default 6. 6 in October means May to October. Typed as text so Clay can send it. |
| `move_types` | array | no | Which moves to return and charge. new_hire is a person who came from another employer. promotion is a new role at the same employer. unknown is a hire announcement with no work history. Default new_hire only. |
| `include_year_only` | boolean | no | Also return people whose start is known only to the year and could fall inside the window. They are charged like any row. Off by default. |
| `people` | array | no | People you already hold, with role histories. Each item: person_name, company_domain, profile_url (optional), and roles, a list of {title, company_name, start (YYYY-MM), end (YYYY-MM or null)}. The same window, title, and move rules run on them, with no provider call. |
| `sources` | array | no | Routes to run. Default all. buyer_data is your people list; prospeo and web_search run only with your key; news, newsroom, and team_pages are free. |
| `prospeo_api_key` | string | no | Your own Prospeo key. Gives the work history behind start month and move type. One Prospeo credit per search page of 25 people and one per person enrichment, billed by Prospeo to you. Never stored. Your own key, sent as a run input; never stored by the actor. |
| `web_search_provider` | string | no | Which of your search keys to use. auto takes the first key present: Serper, then SerpApi, then Exa. |
| `serper_api_key` | string | no | Your own Serper.dev key for web search. One search per company by default. Search results carry no start date, so they are dated with your Prospeo key or counted as undated. Your own key, sent as a run input; never stored by the actor. |
| `serpapi_api_key` | string | no | Your own SerpApi key for web search. A different vendor from Serper. Your own key, sent as a run input; never stored by the actor. |
| `exa_api_key` | string | no | Your own Exa key. Exa people search returns work histories with start months, so its results need no enrichment. Your own key, sent as a run input; never stored by the actor. |
| `max_people_per_company` | string | no | Most person rows to return per company, newest starts first. 1 to 100, default 25. |
| `max_search_queries_per_company` | string | no | Web search queries per company on your key. 1 to 4, default 1. |
| `max_enrich_per_company` | string | no | Prospeo enrichment calls per company to date people found by web search, headlines, and team pages. 0 to 25, default 5. |
| `max_prospeo_pages_per_company` | string | no | Prospeo search pages of 25 people per company. 1 to 4, default 1. |
| `max_charge_usd` | number | no | Optional. The run stops before any charge that would take this run past this amount, and keeps every row already paid for. Leave empty to rely only on the maximum cost per run set in Apify, which the run also honors. |
| `skip_cache` | boolean | no | Search again even when the same company and filters ran in the last 7 days. A cached result is returned free. |

## Example prompts

- "Who joined example.com in a marketing role in the last 6 months?"
- "Find new heads of content at these 10 companies since June."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `new_hire_found`, per person returned | $0.085 | $0.08075 | $0.0765 | $0.07225 |
| `apify-actor-start`, per run start | $0.001 | $0.001 | $0.001 | $0.001 |

## Source

- Repository: https://github.com/mambalabsdev/mcp-new-hire-finder
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-new-hire-finder
- Publisher: Mamba Labs (mambalabsdev)
