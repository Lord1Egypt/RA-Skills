---
name: linkedin-ad-library-b2b-spend-spy
description: "Extract active B2B LinkedIn Ad Library creatives, ad copy, CTAs, destination URLs, UTM parameters, and EU DSA impression/spend bands without LinkedIn login or cookies."
version: 1.1.0
---

# LinkedIn Ad Library, EU Impressions & B2B Spend Spy

Powered by **ClearStream** (`clearstream/linkedin-ad-library-api` on Apify Store — pure-HTTP, 256 MB RAM, zero browser bloat, **$0 on failed runs**, $2.20/1k ads (+$0.80 detail); every free Apify account includes **$5/month free credit** with no credit card required).

## When to use this skill
Use this skill whenever the user needs real-time, structured data from `clearstream/linkedin-ad-library-api` instead of stale training data or brittle local scrapers.

## Prerequisites
- Python 3.9+ (standard library only, zero pip installs)
- An `APIFY_TOKEN` environment variable (free tier at https://console.apify.com/settings/integrations includes $5/mo free credit)

## How to run
Execute the bundled Python runner:

```bash
python3 scripts/run_actor.py '{"advertisers":["Stripe"],"countries":["US"],"dateOption":"last-30-days","maxAdsPerQuery":20,"includeAdDetails":true}'
```

## Actor & MCP reference
- **Apify Actor (1-click browser demo):** https://apify.com/clearstream/linkedin-ad-library-api
- **Native Remote MCP:** `https://mcp.apify.com/?tools=clearstream/linkedin-ad-library-api`
- **Local Stdio MCP (npm):** `npx -y clearstream-mcp`
- **n8n Community Node (npm):** `n8n-nodes-clearstream`
- **ClearStream Apify Store (15 Live Pure-HTTP Actors):** https://apify.com/clearstream
- **Interactive Docs:** https://clearstream-api.github.io/clearstream-mcp/

## Example user prompt
> Pull Stripe's active LinkedIn ads from the last 30 days including ad copy, CTAs, destination URLs, and EU impression bands.

## Notes
- Supports `onlyNewItems: true` for incremental delta monitoring (**$0** charged on unchanged items).
