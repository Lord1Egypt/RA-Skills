---
name: sec-edgar-filings-xbrl-form4
description: "Pull live SEC EDGAR 10-K, 10-Q, 8-K filings, parsed Form 4 XML insider buys/sells, structured XBRL financial ratios (revenue, margins, FCF, debt), automated red-flag alerts, and clean RAG Markdown chunks."
version: 1.1.0
---

# SEC EDGAR 10-K/10-Q XBRL & Form 4 Insider Tracker

Powered by **ClearStream** (`clearstream/sec-edgar-filings-rag-api` on Apify Store — pure-HTTP, 256 MB RAM, zero browser bloat, **$0 on failed runs**, $2.25/1k filings; every free Apify account includes **$5/month free credit** with no credit card required).

## When to use this skill
Use this skill whenever the user needs real-time, structured data from `clearstream/sec-edgar-filings-rag-api` instead of stale training data or brittle local scrapers.

## Prerequisites
- Python 3.9+ (standard library only, zero pip installs)
- An `APIFY_TOKEN` environment variable (free tier at https://console.apify.com/settings/integrations includes $5/mo free credit)

## How to run
Execute the bundled Python runner:

```bash
python3 scripts/run_actor.py '{"tickersOrCiks":["NVDA","AAPL"],"formTypes":["10-K","10-Q","4"],"maxFilingsPerCompany":5,"includeXbrlFinancials":true,"includeInsiderTrades":true}'
```

## Actor & MCP reference
- **Apify Actor (1-click browser demo):** https://apify.com/clearstream/sec-edgar-filings-rag-api
- **Native Remote MCP:** `https://mcp.apify.com/?tools=clearstream/sec-edgar-filings-rag-api`
- **Local Stdio MCP (npm):** `npx -y clearstream-mcp`
- **n8n Community Node (npm):** `n8n-nodes-clearstream`
- **ClearStream Apify Store (15 Live Pure-HTTP Actors):** https://apify.com/clearstream
- **Interactive Docs:** https://clearstream-api.github.io/clearstream-mcp/

## Example user prompt
> Pull NVDA and AAPL latest SEC 10-K/10-Q financial ratios, recent Form 4 insider trades, and highlight any financial red flags.

## Notes
- Supports `onlyNewItems: true` for incremental delta monitoring (**$0** charged on unchanged items).
