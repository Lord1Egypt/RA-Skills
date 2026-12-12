---
name: vc-accelerator-portfolio-list-builder-mcp
description: "MCP server for VC and Accelerator Portfolio List Builder. Portfolio companies of Y Combinator, a16z, Sequoia, Accel, and any portfolio page, with domain, website, and stage. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Vc Accelerator Portfolio List Builder MCP server (build_portfolio_list) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Vc Accelerator Portfolio List Builder MCP"
  source: "https://github.com/mambalabsdev/mcp-vc-accelerator-portfolio-list-builder"
  npm: "@mambalabsdev/mcp-vc-accelerator-portfolio-list-builder"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Vc Accelerator Portfolio List Builder MCP

## What this does

Y Combinator is read from its public company directory and can be filtered by batch, industry, region, status, and search words. Andreessen Horowitz (a16z), Sequoia Capital, Accel, Index Ventures, Founders Fund, Greylock, Lightspeed Venture Partners, Khosla Ventures, First Round Capital, Techstars, and Antler are built in, and any other portfolio page works by URL. Each source also returns one free summary row with the count and the way it was read, or the reason it returned nothing. Pages are read from the investor's own site and robots.txt is obeyed.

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
    "mamba-vc-accelerator-portfolio-list-builder": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-vc-accelerator-portfolio-list-builder"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `build_portfolio_list`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults. Numbers and yes or no options can be given as a number or boolean (100, true) or as text ("100", "true"); the server always sends them to the actor as text, which is what the actor accepts; a value that does not parse comes back as one free row that names the field.

| Input | Type | Required | Description |
|---|---|---|---|
| `investors` | array | no | Built in names or portfolio page URLs, up to 25. Default Y Combinator. |
| `yc_batches` | array | no | Y Combinator batches, for example S24, W25. |
| `yc_industries` | array | no | Y Combinator industries. |
| `yc_regions` | array | no | Y Combinator regions. |
| `yc_status` | array | no | active, acquired, public, inactive. |
| `yc_query` | string | no | Words to search the Y Combinator directory for. |
| `max_companies_per_source` | number or string | no | Company rows per source, up to 10000, such as 100 or "100". Default 500. |
| `open_company_pages` | boolean or string | no | true or false, or "true" or "false". Open per company pages when needed. Default true. |
| `max_detail_pages` | number or string | no | Company pages opened per source, up to 1000. Default 200. |
| `yc_company_pages` | boolean or string | no | true or false, or "true" or "false". Y Combinator only: open each company's YC page for founder names, founder LinkedIn links, and the open role count. Needs `open_company_pages` true. Default false. |
| `only_new` | boolean or string | no | true or false, or "true" or "false". Skip companies an earlier run returned. Default false. |
| `state_key` | string | no | Name for the only new companies memory. |
| `max_charge_usd` | number or string | no | Optional cost cap for the run, in USD. |
| `proxy_mode` | string | no | auto or direct. Default auto. |

## Example prompts

- "List the Y Combinator W25 companies in fintech with their websites."
- "Which companies are in Accel's and Greylock's portfolios?"
- "Pull the portfolio of https://example.vc/portfolio into a table."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `company-row`, per portfolio company with a domain | $0.007 | $0.00665 | $0.0063 | $0.00595 |
| `apify-actor-start`, per run start | $0.0025 | $0.0025 | $0.0025 | $0.0025 |

Rows with no domain, source summary rows, and already delivered companies are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-vc-accelerator-portfolio-list-builder
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-vc-accelerator-portfolio-list-builder
- Publisher: Mamba Labs (mambalabsdev)
