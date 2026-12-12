---
name: seo-technical-audit-ai-geo
description: "Run 67+ signal technical SEO, JSON-LD schema, canonical, sitemap, llms.txt, and 6 AI-search bot (GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot, Google-Extended) crawlability audits in ~1.3s (256 MB RAM)."
version: 1.1.0
---

# Technical SEO, Schema & 2026 AI-Search (GEO) Site Auditor

Powered by **ClearStream** (`clearstream/seo-technical-audit-ai-api` on Apify Store — pure-HTTP, 256 MB RAM, zero browser bloat, **$0 on failed runs**, $4.90/1k pages; every free Apify account includes **$5/month free credit** with no credit card required).

## When to use this skill
Use this skill whenever the user needs real-time, structured data from `clearstream/seo-technical-audit-ai-api` instead of stale training data or brittle local scrapers.

## Prerequisites
- Python 3.9+ (standard library only, zero pip installs)
- An `APIFY_TOKEN` environment variable (free tier at https://console.apify.com/settings/integrations includes $5/mo free credit)

## How to run
Execute the bundled Python runner:

```bash
python3 scripts/run_actor.py '{"urls":["https://apify.com"],"checkDomainFiles":true,"followRedirects":true}'
```

## Actor & MCP reference
- **Apify Actor (1-click browser demo):** https://apify.com/clearstream/seo-technical-audit-ai-api
- **Native Remote MCP:** `https://mcp.apify.com/?tools=clearstream/seo-technical-audit-ai-api`
- **Local Stdio MCP (npm):** `npx -y clearstream-mcp`
- **n8n Community Node (npm):** `n8n-nodes-clearstream`
- **ClearStream Apify Store (15 Live Pure-HTTP Actors):** https://apify.com/clearstream
- **Interactive Docs:** https://clearstream-api.github.io/clearstream-mcp/

## Example user prompt
> Audit https://apify.com for technical SEO, JSON-LD schema, llms.txt presence, and whether any of the 6 major AI search bots are blocked in robots.txt.

## Notes
- Supports `onlyNewItems: true` for incremental delta monitoring (**$0** charged on unchanged items).
