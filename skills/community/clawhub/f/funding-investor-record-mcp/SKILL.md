---
name: funding-investor-record-mcp
description: "MCP server for the Mamba Labs Funding Record from SEC and Companies House actor on Apify. Get a company funding record from SEC Form D, Companies House and press, each labelled. Use when you want an AI agent to call the Funding Investor Record MCP server (get_company_funding_record) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Funding Investor Record MCP"
  source: "https://github.com/mambalabsdev/mcp-funding-investor-record"
  npm: "@mambalabsdev/mcp-funding-investor-record"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Funding Investor Record MCP

## What this does

Give it a company name and domain and it reads primary sources and returns a funding record: SEC EDGAR Form D amounts, UK Companies House registration details, and press coverage of funding rounds. One flat row per company.

Every number travels with a `source_of_record` saying whether it came from a legal filing or from a press release, because those are not the same kind of fact and merging them is the defect this tool exists to prevent. Only an exact entity match, after corporate suffixes are stripped, populates an amount. A near match such as a differently named subsidiary goes to separate `related_entity` columns as a named lead and can never be summed into a total. This is not Crunchbase and not a resold database, so it returns less than a database would and what it returns has a filing behind it.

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
    "mamba-funding-investor-record": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-funding-investor-record"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_company_funding_record`.

## Inputs

- `company_domain` (optional): bare company domain, for example `notion.com`. Used to derive a company name when none is given, and carried on the row as the join key.
- `companies` (optional): One company per line: a domain (gymshark.com), or a domain, a comma, and the company name (gymshark.com, Gymshark). Each line is one company in the run. When this list is set it replaces Company Domain and Company Name.
- `company_name` (optional but strongly recommended): every source here is searched by name rather than by domain, and the name is what the entity gate compares a filing against. A wrong or missing name is the largest source of wrong rows.
- `sources` (optional): which sources to query. One of `all`, `regulatory`, `sec_only`, `uk_only` or `press_only`. Regulatory sources are filings and are authoritative; press is the most recent and least verified. Choose `regulatory` when a number has to be defensible and `all` when recency matters more.
- `lookbackMonths` (optional): how far back to consider a filing. One of `12`, `24`, `36`, `60` or `120`, with 36 months the default. A Form D from six years ago is a real filing and usually not a current signal, and this is where you say which you mean.
- `minAmountUsd` (optional): one of `none`, `1000000`, `5000000`, `10000000` or `50000000`. It sets `amount_meets_threshold` on the row so you can filter to material raises without writing the comparison yourself. It never drops a row and never changes the amount returned.
- `companiesHouseApiKey` (optional): your own Companies House REST API key, free at developer.company-information.service.gov.uk. Without one the UK columns report `skipped` rather than guessing, and the SEC and press sources still run.
- `skipCache` (optional): when false (the default) a successful lookup is cached for seven days and reused. Set true to force a fresh fetch.
- `max_charge_usd` (optional): a cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. Omit it to rely on the maximum cost per run set in Apify.

## Example prompts

- "Get the funding record for Anthropic at anthropic.com."
- "Has Notion filed a Form D in the last 24 months? Regulatory sources only."
- "Look up funding for this UK company and flag anything above 10 million dollars."
- "Show me press reported funding for figma.com and keep it separate from any filing."

## Pricing

Price per event on the Apify FREE plan, from the live pricing record; paid Apify plans pay less per event.

| Event | Price (USD) |
| --- | --- |
| Actor Start (`apify-actor-start`) | 0.00005 |
| Company checked (`company-checked`) | 0.0045 |
| Filing found (`filing-found`) | 0.006 |
| Press signal found (`press-signal-found`) | 0.004 |

## Source

- Repository: https://github.com/mambalabsdev/mcp-funding-investor-record
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-funding-investor-record
- Publisher: Mamba Labs (mambalabsdev)
