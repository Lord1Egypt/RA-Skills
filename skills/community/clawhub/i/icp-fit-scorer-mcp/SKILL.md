---
name: icp-fit-scorer-mcp
description: "MCP server for ICP Fit Scorer. Scores a company against your ideal customer profile with weighted signals via Apify. Returns a 0 to 100 score, a tier, and a per-signal breakdown. Clay-ready output. Use when you want an AI agent to call the ICP Fit Scorer MCP server (list_icp_templates, score_icp_fit) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "ICP Fit Scorer MCP"
  source: "https://github.com/mambalabsdev/mcp-icp-fit-scorer"
  npm: "@mambalabsdev/mcp-icp-fit-scorer"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# ICP Fit Scorer MCP

## What this does

Give it a company domain and a definition of your ICP, and it scores the company on weighted signals, returning a 0 to 100 score, an A to D tier, and a per-signal breakdown. Define your ICP three ways: a prebuilt template, a JSON scoring config, or a plain-English description (which uses your own LLM key). Turn on `fetch_signals` and the actor will gather hiring and tech-stack signals for you before scoring. One flat row, ready for Clay, a CRM, or an AI agent workflow. All of the scoring runs on Apify. This package is a thin client that calls the actor and hands back the result.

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
    "mamba-icp-fit-scorer": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-icp-fit-scorer"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tools: `list_icp_templates`, `score_icp_fit`.

## Inputs

Every input the tool accepts, generated from the server's own tool list.

### `score_icp_fit`

| Input | Type | Required | Description |
| --- | --- | --- | --- |
| `company_domain` | string | yes | The primary domain of the company to score. Example: clay.com |
| `company_name` | string | no | Optional display name of the company. |
| `template` | one of `full_signal`, `saas_outbound`, `b2b_services`, `fintech`, `smb_local`, `enterprise` | no | Name of a prebuilt scoring config, one of the six the actor ships: full_signal, saas_outbound, b2b_services, fintech, smb_local, enterprise. Alternative to scoring_config or icp_description. Call list_icp_templates to see them. |
| `scoring_config` | object | no | JSON object of scoring weights. Alternative to template or icp_description. |
| `icp_description` | string | no | Plain-English description of your target ICP. Requires llm_api_key. Alternative to template or scoring_config. |
| `llm_api_key` | string | no | Your OpenAI or Anthropic API key. Required only when using icp_description. |
| `llm_provider` | one of `openai`, `anthropic` | no | LLM provider to use with icp_description: openai or anthropic. |
| `fetch_signals` | boolean | no | If true, the actor fetches hiring and tech-stack signals for the company automatically before scoring. |
| `include_explanation` | boolean | no | If true, adds a score_explanation string to the output describing how the score was derived. |
| `tier_thresholds` | object | no | Optional. Minimum score for each tier as { "tier_a": number, "tier_b": number, "tier_c": number }. Scores at or above tier_a are A, tier_b are B, tier_c are C, else D. Defaults to 80 / 60 / 40. |
| `funded_within_days` | integer | no | Optional. How recent a funding round must be to count for the recently_funded signal, in days. Defaults to 540 (18 months). |
| `min_score_to_output` | integer | no | If set, rows scoring below this threshold are skipped from output (not pushed to dataset). Skipped rows are logged only. |
| `previous_score` | integer | no | Previous ICP score for this company. If provided, output includes score_change and score_trend fields. |
| `gtm_hiring_signal` | string | no | Whether the company is actively hiring for GTM/sales roles. Accepts a boolean-like string ("true"/"false"). Sent as a string for Clay compatibility and coerced to boolean at runtime. |
| `gtm_role_count` | string | no | Number of open GTM/sales roles. Scores via the gtm_role_count_strong signal when at or above min_gtm_roles (default 2). Accepts a numeric string (e.g. "8"). Sent as a string for Clay compatibility and coerced to integer at runtime. |
| `uses_hubspot` | string | no | Whether the company uses HubSpot. Accepts a boolean-like string ("true"/"false"). Sent as a string for Clay compatibility and coerced to boolean at runtime. |
| `uses_salesforce` | string | no | Whether the company uses Salesforce. Accepts a boolean-like string ("true"/"false"). Sent as a string for Clay compatibility and coerced to boolean at runtime. |
| `uses_clay` | string | no | Whether the company uses Clay. Accepts a boolean-like string ("true"/"false"). Sent as a string for Clay compatibility and coerced to boolean at runtime. |
| `crm_detected` | string | no | Whether any CRM was detected. Accepts a boolean-like string ("true"/"false") or any non-empty CRM name (e.g. "Salesforce"). Sent as a string for Clay compatibility and coerced to boolean at runtime. Auto-derived from uses_hubspot/uses_salesforce if not set. |
| `seq_tool_detected` | string | no | Whether a sales sequencing tool (Outreach, SalesLoft, Apollo, Lemlist) was detected. Accepts a boolean-like string ("true"/"false") or any non-empty tool name (e.g. "Outreach"). Sent as a string for Clay compatibility and coerced to boolean at runtime. |
| `tech_stack` | string | no | Comma-separated list of technologies. Used to auto-detect CRM/sequencing tools if booleans are not set. |
| `headcount` | string | no | Current employee headcount. Accepts a numeric string (e.g. "3000"). Sent as a string for Clay compatibility and coerced to integer at runtime. |
| `headcount_min` | integer | no | Minimum headcount for the headcount_in_range signal. |
| `headcount_max` | integer | no | Maximum headcount for the headcount_in_range signal. |
| `headcount_in_range` | boolean | no | Override: whether headcount is in your target range. |
| `employee_band` | string | no | Firmographic employee band from the Company Firmographic Enricher (Actor ID YlUtLWjfPpqykmB8g), e.g. "201-500". Scores via employee_band_match when it is in target_employee_bands. |
| `revenue_estimate` | string | no | Estimated annual revenue in dollars from the Company Firmographic Enricher (Actor ID YlUtLWjfPpqykmB8g). Scores via revenue_in_range. Accepts a numeric string (e.g. "50000000"). Coerced to integer at runtime. |
| `hq_location` | string | no | Headquarters location from the Company Firmographic Enricher (Actor ID YlUtLWjfPpqykmB8g). Carried for reference; not currently scored. |
| `founded_year` | string | no | Year the company was founded, from the Company Firmographic Enricher (Actor ID YlUtLWjfPpqykmB8g). Carried for reference; not currently scored. Accepts a numeric string (e.g. "2015"). |
| `recently_funded` | boolean | no | Override: whether the company was recently funded (within funded_within_days, default 540). |
| `last_funding_date` | string | no | ISO date of last funding round (legacy field; latest_funding_date is preferred). Used to auto-detect recently_funded if the boolean is not set. |
| `latest_funding_date` | string | no | ISO date of the latest funding round (from C1 Funding & Press Signal Scanner when it ships). Drives recently_funded against funded_within_days. |
| `latest_funding_amount` | string | no | Dollar amount of the latest funding round (from C1 when it ships). Scores via well_funded when at or above min_funding_amount (default 1000000). Accepts a numeric string (e.g. "50000000"). |
| `funding_stage` | string | no | Funding stage (e.g. seed, series_a, series_b, growth). Used to infer recently_funded. |
| `industry` | string | no | The company's industry (from the Company Firmographic Enricher, Actor ID YlUtLWjfPpqykmB8g). |
| `industry_match` | boolean | no | Override: whether the company's industry matches your target list. |
| `target_industries` | string | no | Comma-separated list of target industries for the industry_match signal. |
| `social_platforms_found` | string | no | Number of official social platforms found, from the Company Social Presence Mapper (Actor ID 4k6CCemkgBDz18m2h). Scores via social_presence when at or above min_social_platforms (default 2). Accepts a numeric string. |
| `total_followers` | string | no | Total social followers across platforms, from the Company Social Presence Mapper (Actor ID 4k6CCemkgBDz18m2h). Scores via strong_social_following when at or above min_total_followers (default 1000). Accepts a numeric string. |
| `has_linkedin` | string | no | Whether a company LinkedIn page was found, from the Company Social Presence Mapper (Actor ID 4k6CCemkgBDz18m2h) or the Domain to LinkedIn URL Resolver (Actor ID 3HtnSaqPHOg1Qg5gx). Contributes to social_presence. Accepts a boolean-like string. |
| `has_twitter` | string | no | Whether a company X/Twitter profile was found, from the Company Social Presence Mapper (Actor ID 4k6CCemkgBDz18m2h). Contributes to social_presence. Accepts a boolean-like string. |
| `job_count` | string | no | Number of open jobs found, from the Job Board Keyword Signal Scanner (Actor ID 4DvqpvhMR74NLcDDY). Scores via active_hiring_volume when at or above min_job_count (default 3). Accepts a numeric string. |
| `keyword_match_count` | string | no | Number of target-keyword matches found, from the Job Board Keyword Signal Scanner (Actor ID 4DvqpvhMR74NLcDDY). Scores via keyword_signal_match when at or above min_keyword_matches (default 1). Accepts a numeric string. |
| `max_charge_usd` | number | no | Optional spending cap for this call, in USD. The actor stops before any charge that would take the run past this amount and keeps every row already charged. |

### `list_icp_templates`

No inputs. Returns the six prebuilt template names `score_icp_fit` accepts, with the actor's note on how they differ. It answers locally: no Apify run, no token, and no charge.

Define your ICP with exactly one of `template`, `scoring_config`, or `icp_description`.

This server exposes the single-company scoring path. The actor also supports batch inputs (a dataset or CSV of companies) and a results webhook. For those, run the actor directly on Apify.

## Example prompts

- "Score clay.com against the b2b_saas template and fetch its signals."
- "How well does stripe.com fit an ICP of mid-market fintech companies? Explain the score."
- "Score figma.com with my scoring config and include the per-signal breakdown."
- "Rate openai.com against this ICP description: enterprise AI teams hiring for go-to-market."

## Pricing

You pay per event on Apify, billed to your own Apify account. Prices from the live pricing record, read 2026-10-16:

| Event | Price per event (USD) | Fires when |
| --- | --- | --- |
| `apify-default-dataset-item` | $0.05 on the Free plan, down to $0.0425 on higher Apify plans | Single result in the default dataset. |
| `apify-actor-start` | $0.00005 | Charged when the Actor starts running. Number of events charged depends on Actor memory (one event per GB, minimum one event). |

The [actor's Apify page](https://apify.com/mambalabs/icp-account-lead-scoring-fit-scorer-0-100-for-clay) carries the current prices. Running this server consumes Apify credits.

## Source

- Repository: https://github.com/mambalabsdev/mcp-icp-fit-scorer
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-icp-fit-scorer
- Publisher: Mamba Labs (mambalabsdev)
