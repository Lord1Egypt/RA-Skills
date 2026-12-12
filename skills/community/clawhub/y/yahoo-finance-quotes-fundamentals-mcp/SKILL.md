---
name: yahoo-finance-quotes-fundamentals-mcp
description: "MCP server for Yahoo Finance Quotes and Fundamentals. Stock quotes, valuation ratios, financial statements, price history, and dividends per ticker. No Yahoo login or key. Runs on Apify. Clay-ready output. Use when you want an AI agent to call the Yahoo Finance Quotes Fundamentals MCP server (get_yahoo_finance_data) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Yahoo Finance Quotes Fundamentals MCP"
  source: "https://github.com/mambalabsdev/mcp-yahoo-finance-quotes-fundamentals"
  npm: "@mambalabsdev/mcp-yahoo-finance-quotes-fundamentals"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Yahoo Finance Quotes Fundamentals MCP

## What this does

Give tickers or company names. For each symbol you get one summary row: price, change, volume, day and 52 week range, market cap, valuation ratios, sector, and the latest annual revenue, net income, EBITDA, free cash flow, assets, debt, cash, EPS, and shares. Ask for fundamentals, price_history, or dividends to add flat rows per statement line and period, per price bar, or per dividend.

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
    "mamba-yahoo-finance-quotes-fundamentals": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-yahoo-finance-quotes-fundamentals"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `get_yahoo_finance_data`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `symbols` | array | no | Yahoo Finance symbols, up to 500 per run with company_names. Stocks (AAPL), other exchanges (SAP.DE, 7203.T, VOD.L), ETFs (SPY), indexes (^GSPC), crypto (BTC-USD), currencies (EURUSD=X), and futures (GC=F). |
| `company_names` | array | no | Optional. Company names to look up, such as Tesla or Siemens. Each takes the listed equity whose name matches, else the first one Yahoo Finance returns, shown in the symbol column. Use symbols when you know the ticker. |
| `outputs` | array | no | Any of quote, fundamentals, price_history, dividends. Default: quote. quote: one summary row per symbol with price, change, volume, day and 52 week range, valuation ratios, sector, and the latest annual figures. fundamentals: also one row per statement line and period. price_history: one row per bar. dividends: one row per dividend in the history range. |
| `statement_period` | string | no | annual (about 4 years), quarterly (about 5 quarters), or both. Applies to the fundamentals rows. |
| `history_range` | string | no | For price_history and dividends: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, or max. |
| `history_interval` | string | no | Bar size for price_history: 1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d, 5d, 1wk, 1mo, or 3mo. Yahoo serves minute bars for recent days only. |
| `max_charge_usd` | string | no | Optional. The run stops before a charge that would pass this amount. Summary rows are always returned. |
| `proxy_mode` | string | no | auto (default): requests go through the Apify proxy pool. residential: every request uses residential addresses. A reliability setting only; it does not change what you pay. |

## Example prompts

- "What are Apple's market cap, P/E ratio, and last annual revenue?"
- "Compare net income and free cash flow for MSFT, GOOGL, and META over the last 4 years."
- "Give me daily closing prices for NVDA over the last 3 months."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `symbol-report`, one symbol with data: its summary row | $0.0015 | $0.001425 | $0.00135 | $0.001275 |
| `detail-rows`, each block of up to 100 statement, price, or dividend rows on one symbol | $0.003 | $0.00285 | $0.0027 | $0.00255 |
| `apify-actor-start`, per run start | $0.0025 | $0.0025 | $0.0025 | $0.0025 |

An unknown symbol, a name with no match, a refused or partly read symbol, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-yahoo-finance-quotes-fundamentals
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-yahoo-finance-quotes-fundamentals
- Publisher: Mamba Labs (mambalabsdev)
