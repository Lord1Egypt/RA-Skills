---
name: google-trends-breakout-news-monitor
description: "Fetch Google Trends interest over time, Breakout Momentum Scores, US/global regional maps, rising related queries, and daily trending RSS feeds over pure HTTP (256 MB RAM)."
version: 1.1.0
---

# Google Trends Breakout Momentum & Rising Queries Monitor

Powered by **ClearStream** (`clearstream/google-trends-realtime-api` on Apify Store — pure-HTTP, 256 MB RAM, zero browser bloat, **$0 on failed runs**, $4.50/1k keywords; every free Apify account includes **$5/month free credit** with no credit card required).

## When to use this skill
Use this skill whenever the user needs real-time, structured data from `clearstream/google-trends-realtime-api` instead of stale training data or brittle local scrapers.

## Prerequisites
- Python 3.9+ (standard library only, zero pip installs)
- An `APIFY_TOKEN` environment variable (free tier at https://console.apify.com/settings/integrations includes $5/mo free credit)

## How to run
Execute the bundled Python runner:

```bash
python3 scripts/run_actor.py '{"keywords":["claude code","cursor ai","mcp server"],"geo":"US","timeframe":"today 12-m","includeRegionalInterest":true,"includeRelatedQueries":true,"includeDailyTrendingRss":true}'
```

## Actor & MCP reference
- **Apify Actor (1-click browser demo):** https://apify.com/clearstream/google-trends-realtime-api
- **Native Remote MCP:** `https://mcp.apify.com/?tools=clearstream/google-trends-realtime-api`
- **Local Stdio MCP (npm):** `npx -y clearstream-mcp`
- **n8n Community Node (npm):** `n8n-nodes-clearstream`
- **ClearStream Apify Store (15 Live Pure-HTTP Actors):** https://apify.com/clearstream
- **Interactive Docs:** https://clearstream-api.github.io/clearstream-mcp/

## Example user prompt
> Compare 12-month US Google Trends momentum and rising breakout queries for 'claude code', 'cursor ai', and 'mcp server'.

## Notes
- Supports `onlyNewItems: true` for incremental delta monitoring (**$0** charged on unchanged items).
