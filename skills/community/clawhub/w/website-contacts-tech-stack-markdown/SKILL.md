---
name: website-contacts-tech-stack-markdown
description: "Crawl priority /contact and /about pages in 256 MB RAM to extract verified business emails, phones, social profiles, 90+ SaaS/analytics tech signatures, A+..D lead scores, and clean LLM Markdown."
version: 1.1.0
---

# Website Contact Emails, 90+ Tech Stack & LLM Markdown Extractor

Powered by **ClearStream** (`clearstream/website-contact-tech-markdown-api` on Apify Store — pure-HTTP, 256 MB RAM, zero browser bloat, **$0 on failed runs**, $2.50/1k sites; every free Apify account includes **$5/month free credit** with no credit card required).

## When to use this skill
Use this skill whenever the user needs real-time, structured data from `clearstream/website-contact-tech-markdown-api` instead of stale training data or brittle local scrapers.

## Prerequisites
- Python 3.9+ (standard library only, zero pip installs)
- An `APIFY_TOKEN` environment variable (free tier at https://console.apify.com/settings/integrations includes $5/mo free credit)

## How to run
Execute the bundled Python runner:

```bash
python3 scripts/run_actor.py '{"urls":["https://apify.com","https://basecamp.com"],"maxPagesPerDomain":3,"includeMarkdown":true,"extractEmails":true,"detectTechStack":true}'
```

## Actor & MCP reference
- **Apify Actor (1-click browser demo):** https://apify.com/clearstream/website-contact-tech-markdown-api
- **Native Remote MCP:** `https://mcp.apify.com/?tools=clearstream/website-contact-tech-markdown-api`
- **Local Stdio MCP (npm):** `npx -y clearstream-mcp`
- **n8n Community Node (npm):** `n8n-nodes-clearstream`
- **ClearStream Apify Store (15 Live Pure-HTTP Actors):** https://apify.com/clearstream
- **Interactive Docs:** https://clearstream-api.github.io/clearstream-mcp/

## Example user prompt
> Extract contact emails, social links, detected SaaS tech stack, and clean LLM Markdown for apify.com and basecamp.com.

## Notes
- Supports `onlyNewItems: true` for incremental delta monitoring (**$0** charged on unchanged items).
