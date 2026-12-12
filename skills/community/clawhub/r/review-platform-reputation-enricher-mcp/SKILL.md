---
name: review-platform-reputation-enricher-mcp
description: "MCP server for the Mamba Labs Trustpilot Reputation Enricher actor on Apify. Resolve a company domain to its Trustpilot rating, review count and claimed status. Use when you want an AI agent to call the Review Platform Reputation Enricher MCP server (get_trustpilot_reputation) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Review Platform Reputation Enricher MCP"
  source: "https://github.com/mambalabsdev/mcp-review-platform-reputation-enricher"
  npm: "@mambalabsdev/mcp-review-platform-reputation-enricher"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Review Platform Reputation Enricher MCP

## What this does

Give it a Trustpilot business unit id, or a company domain, and it returns the TrustScore, review count, star score, and the one to five star breakdown. One flat row per company. By default it reads Trustpilot's public TrustBox data endpoint, which Trustpilot's robots.txt allows. No Trustpilot API key is needed.

The business unit id is the reliable route: supplied, it always resolves. A domain alone resolves only when the company's own site embeds a Trustpilot widget, so most domains come back `not_found` without the id. A row's `trustpilot_business_id` can be fed back as the id on a later call. Setting `publicPageAccess` to `unblocker` reads Trustpilot's public company page through Apify Unblocker instead, which resolves a domain with no id and adds categories, claimed status, and verification. Trustpilot's robots.txt disallows those pages to automated agents, so that route is your call, and it spends Unblocker units from your own Apify account.

The tool keeps four kinds of empty apart: a refused request reports `blocked`, a domain with no business unit reports `not_found`, a value nobody could read reports `not_extractable`, and a source that was never queried reports `skipped`. G2, Capterra and Glassdoor ship as explicit skipped status columns, so the row shape does not change when a source is added.

All of the lookup runs on Apify. This package is a thin client that calls the actor and hands back the result unchanged.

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
    "mamba-review-platform-reputation-enricher": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-review-platform-reputation-enricher"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_trustpilot_reputation`.

## Inputs

- `company_domain` (optional): bare company domain, for example `monzo.com`. Used to look for a Trustpilot business unit id in the company's own widget embed. Supplying `trustpilotBusinessUnitId` instead skips this step and always resolves.
- `company_domains` (optional): Optional. A list of bare company domains, one per line, for example stripe.com. Each domain becomes its own row, so a list of 500 is one run and one start charge instead of 500. Per company fields above (name, handle, ids) apply only to the single Company Domain row, never to the list.
- `include_reviews` (optional): When "true", each company that resolves on Trustpilot also returns its most recent reviews as one row per review (title, text, stars, dates, link), from Trustpilot's permitted widget host. Each review row is charged the existing Reputation Resolved event once. Default "false". Sent as a string for Clay compatibility.
- `max_reviews` (optional): With review rows on, at most this many recent reviews per company, 1 to 40. Default 20.
- `review_language` (optional): Optional language code for review rows, for example "en". Empty: every language.
- `company_name` (optional): carried through to the output row for joining. The lookup is keyed on the business unit id, so the name never changes which business is returned.
- `trustpilotBusinessUnitId` (optional): the 24 character Trustpilot business unit id, for example `57da77be0000ff000594bcdb`. The fastest and most reliable input. Find it in the page source of any site running a Trustpilot widget, as `data-businessunit-id`, or reuse `trustpilot_business_id` from an earlier row.
- `publicPageAccess` (optional): `off` (the default) or `unblocker`. `unblocker` reads Trustpilot's public company page through Apify Unblocker, which resolves a domain with no id and adds categories, claimed status, and verification. A row resolved this way charges `public-page-profile-returned` instead of `reputation-resolved`, never both.
- `minReviewCount` (optional): one of `none`, `10`, `50`, `100` or `500`. It sets `rating_is_meaningful` on the row. A 5.0 rating from two reviews and a 4.2 from nine hundred are not comparable numbers, and this is the column that says which one you are looking at. It never drops a row and never changes the rating returned.
- `includeCategories` (optional): has no effect on the default route, because Trustpilot publishes categories only on its public company page. `trustpilot_categories` is null unless `publicPageAccess` is `unblocker`. Kept so saved configurations keep working.
- `sources` (optional): which review sources to query. Version 1 serves `trustpilot` only. G2, Capterra and Glassdoor appear as columns and always report `skipped`, with the reason on the row. This setting exists so a saved configuration keeps working when a source is added.
- `skipCache` (optional): when false (the default) a successful lookup is cached for seven days and reused. Set true to force a fresh fetch.
- `max_charge_usd` (optional): spending cap for this call, in USD. The actor stops before any charge that would take the run past this amount and keeps every row already charged.

## Example prompts

- "Get the Trustpilot rating for the business unit 4992d8e10000640005041a9a."
- "What is the star breakdown for this company on Trustpilot?"
- "Look up this domain's Trustpilot reputation and flag it only if it has at least 100 reviews."
- "Is this company's Trustpilot profile claimed and verified? Use the public page route."

## Pricing

You pay per event on Apify, billed to your own Apify account. Prices from the live pricing record, read 2026-10-16:

| Event | Price per event (USD) | Fires when |
| --- | --- | --- |
| `apify-actor-start` | $0.00005 | Charged when the Actor starts running. Number of events charged depends on Actor memory (one event per GB, minimum one event). |
| `company-checked` | $0.003 on the Free plan, down to $0.0021 on higher Apify plans | Once per company for which the Trustpilot business unit lookup completed and a non degraded row was produced, whether or not anything was found. A not_found row fires this event, because looking and finding nothing is a real answer and it is the work you asked for. A degraded row, where the lookup could not run at all, fires nothing. |
| `reputation-resolved` | $0.0035 on the Free plan, down to $0.00245 on higher Apify plans | Once per company where a Trustpilot business unit was found and its aggregate record returned. Does not fire on a company with no business unit, does not fire when Trustpilot refused the request, and does not fire when no API key was supplied, because in all three cases no reputation record was produced. |
| `public-page-profile-returned` | $0.005 on the Free plan, down to $0.0035 on higher Apify plans | Once per company resolved through the optional public page route, which only runs when you set publicPageAccess to unblocker. It replaces the reputation resolved charge on that row rather than adding to it, so a row is never charged twice, and a run that leaves the setting alone never fires this event at all. |

The [actor's Apify page](https://apify.com/mambalabs/review-platform-reputation-enricher) carries the current prices. Running this server consumes Apify credits.

## Source

- Repository: https://github.com/mambalabsdev/mcp-review-platform-reputation-enricher
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-review-platform-reputation-enricher
- Publisher: Mamba Labs (mambalabsdev)
