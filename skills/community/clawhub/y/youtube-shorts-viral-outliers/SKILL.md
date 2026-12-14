---
name: youtube-shorts-viral-outliers
description: "Extract YouTube Shorts from channels, search queries, or direct URLs with views/hour viral velocity, engagement ratios, and audio metadata."
version: 1.2.0
---

# YouTube Shorts Viral Velocity & Outlier Finder

Powered by **ClearStream** (`clearstream/youtube-shorts-viral-api` on Apify Store — pure-HTTP, 256 MB RAM, zero browser bloat, **$0 on failed runs**, $2.90/1k Shorts; every free Apify account includes `$5/mo` free credit).

- **Apify Store:** https://apify.com/clearstream/youtube-shorts-viral-api
- **MCP Server:** `npx -y clearstream-mcp`
- **n8n Node:** `n8n-nodes-clearstream`

## Quick Run

```bash
export APIFY_TOKEN="your_apify_token"
python3 scripts/run_actor.py '{"searchQueries": ["ai tools"], "sortBy": "viral_score", "maxResultsPerSource": 15, "enrichDetails": true}'
```

## Valid Input Keys

- `searchQueries` (`array`)
- `sortBy` (`string`)
- `maxResultsPerSource` (`integer`)
- `enrichDetails` (`boolean`)
