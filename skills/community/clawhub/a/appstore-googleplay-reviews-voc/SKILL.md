---
name: appstore-googleplay-reviews-voc
description: "Extract unified Apple App Store and Google Play user reviews, star ratings, version regressions, and app metadata in one JSON schema."
version: 1.2.0
---

# App Store & Google Play Unified Reviews VoC Scraper

Powered by **ClearStream** (`clearstream/appstore-googleplay-reviews-api` on Apify Store — pure-HTTP, 256 MB RAM, zero browser bloat, **$0 on failed runs**, $0.09/1k reviews ($0.90/1k metadata); every free Apify account includes `$5/mo` free credit).

- **Apify Store:** https://apify.com/clearstream/appstore-googleplay-reviews-api
- **MCP Server:** `npx -y clearstream-mcp`
- **n8n Node:** `n8n-nodes-clearstream`

## Quick Run

```bash
export APIFY_TOKEN="your_apify_token"
python3 scripts/run_actor.py '{"appleAppIds": ["324684580"], "googlePlayIds": ["com.spotify.music"], "country": "US", "language": "en", "sortBy": "newest", "maxReviewsPerApp": 20, "includeAppMetadata": true}'
```

## Valid Input Keys

- `appleAppIds` (`array`)
- `googlePlayIds` (`array`)
- `country` (`string`)
- `language` (`string`)
- `sortBy` (`string`)
- `maxReviewsPerApp` (`integer`)
- `includeAppMetadata` (`boolean`)
