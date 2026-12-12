---
name: page-finder-extractor-mcp
description: "MCP server for the Mamba Labs Page Finder and Extractor actor on Apify. Company domain in, the named page type located on that company's own website out, with the method that found it and a confidence for that method. Use when you want an AI agent to call the Page Finder and Extractor MCP server (find_company_page) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Page Finder and Extractor MCP"
  source: "https://github.com/mambalabsdev/mcp-page-finder-extractor"
  npm: "@mambalabsdev/mcp-page-finder-extractor"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Page Finder and Extractor MCP

## What this does

Give it a company domain and name a page type. It finds that page on the company's own website and returns the URL, the method that found it, and a confidence for that method.

46 page types. Discovery vocabulary in 11 European languages. Optionally reads the page and returns structured fields.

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
    "mamba-page-finder-extractor": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-page-finder-extractor"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `find_company_page`.

## Inputs

### `find_company_page`

| Input | Required | What it does |
|---|---|---|
| `domain` | one of these three | A single company domain, for example `stripe.com` |
| `domains` | one of these three | Several company domains |
| `companies` | one of these three | Companies by name, as `{name, country?, isin?, ticker?, url?}`. Identity resolution runs first and is charged separately |
| `pageTypes` | no | Which of the 46 page types to find. Default `["pricing"]` |
| `mode` | no | `locate` for URLs, `locate_and_extract` to also read the page. Default `locate` |
| `knownUrls` | no | URLs you already hold, keyed by page type. Skips discovery for those |
| `extractionFields` | no | The page agnostic extraction menu |
| `extractPageTypeFields` | no | Also run the field map bound to the page type. Default `"true"` |
| `maxPagesPerType` | no | 1 to 12, candidate pages opened per type. A number or a numeric string. Default `4` |
| `maxRequestsPerInput` | no | 5 to 200, ceiling on requests per company. A number or a numeric string. Default `60` |
| `allowRender` | no | Open a browser for pages that need JavaScript. Default `"true"` |
| `languageHints` | no | Language codes to try first. Reorders vocabulary, never shortens it |
| `max_charge_usd` | no | Spend cap for the run, in USD. The run starts no company whose worst case cost would cross it and writes one notice row. Empty means no cap of your own |
| `concurrency` | no | How many companies to work on at once. Per company the actor still makes one request at a time with a delay. A number or a numeric string. Default `10` |
| `skipCache` | no | `"true"` forces a fresh crawl instead of the 14 day cache |

The 46 page types: `pricing`, `demo_request`, `free_trial`, `procurement_vendor`, `about`, `leadership_team`, `locations`, `investor_relations`, `annual_report`, `governance`, `security_trust_center`, `compliance_certifications`, `privacy_policy`, `terms_of_service`, `dpa_subprocessors`, `accessibility_statement`, `status_page`, `careers`, `job_board`, `benefits`, `culture`, `documentation`, `api_reference`, `integrations`, `changelog`, `roadmap`, `developer_portal`, `blog`, `press_newsroom`, `case_studies`, `customers_logos`, `resources_library`, `events_webinars`, `podcast`, `media_kit`, `partners`, `reseller_channel`, `affiliate_program`, `marketplace_listing`, `community`, `contact`, `support_help_center`, `login_app`, `sustainability_esg`, `diversity_programs`, `giving_volunteering`.

## What it does and does not do

It reads publicly available pages on the company's own website. It honors `robots.txt` per host including `Crawl-delay`, makes one request at a time per domain with a delay, and sends a descriptive user agent that names it. It does not impersonate a browser, does not sign headers, and does not retry to get around a block. Where a page is publicly served but needs JavaScript to read, a browser renders it; a browser is never used against an access control.

**Personal data.** Two page types can return a named person: `contact` returns the contact block a company publishes on its own contact page, and `about` returns leadership names published on its own about page. Only what the company published, no inferred attributes, no lookups elsewhere. Those records carry `is_personal_data: true` and a `lawful_basis`, so the whole class filters out with one predicate, or leave `contact` and `about` out of `pageTypes` and none is produced. For a roster of people at a company, use [Team Page People Extractor](https://apify.com/mambalabs/team-page-people-extractor) instead.

This server is read only. It starts an actor run and returns the dataset. It writes nothing anywhere else.

## Source

- Repository: https://github.com/mambalabsdev/mcp-page-finder-extractor
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-page-finder-extractor
- Publisher: Mamba Labs (mambalabsdev)
