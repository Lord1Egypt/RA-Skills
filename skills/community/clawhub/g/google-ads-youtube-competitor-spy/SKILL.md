---
name: google-ads-youtube-competitor-spy
description: "Extract active Google Search, Display, and YouTube ad creatives from Google Ads Transparency Center by advertiser domain or keyword with 30d+/90d+ winning-ad longevity."
version: 1.1.0
---

# Google Ads & YouTube Competitor Spy

Powered by **ClearStream** (`clearstream/google-ads-transparency-api` on Apify Store — pure-HTTP, 256 MB RAM, zero browser bloat, **$0 on failed runs**, $2.25/1k ads; every free Apify account includes **$5/month free credit** with no credit card required).

## When to use this skill
Use this skill whenever the user needs real-time, structured data from `clearstream/google-ads-transparency-api` instead of stale training data or brittle local scrapers.

## Prerequisites
- Python 3.9+ (standard library only, zero pip installs)
- An `APIFY_TOKEN` environment variable (free tier at https://console.apify.com/settings/integrations includes $5/mo free credit)

## How to run
Execute the bundled Python runner:

```bash
python3 scripts/run_actor.py '{"queries":["stripe.com"],"region":"US","maxCreatives":20}'
```

## Actor & MCP reference
- **Apify Actor (1-click browser demo):** https://apify.com/clearstream/google-ads-transparency-api
- **Native Remote MCP:** `https://mcp.apify.com/?tools=clearstream/google-ads-transparency-api`
- **Local Stdio MCP (npm):** `npx -y clearstream-mcp`
- **n8n Community Node (npm):** `n8n-nodes-clearstream`
- **ClearStream Apify Store (15 Live Pure-HTTP Actors):** https://apify.com/clearstream
- **Interactive Docs:** https://clearstream-api.github.io/clearstream-mcp/

## Example user prompt
> Pull all active Google Search, Display, and YouTube ads for stripe.com in the US and highlight their longest-running winning creatives.

## Notes
- Supports `onlyNewItems: true` for incremental delta monitoring (**$0** charged on unchanged items).
