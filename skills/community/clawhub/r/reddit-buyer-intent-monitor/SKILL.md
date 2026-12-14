---
name: reddit-buyer-intent-monitor
description: "Extract Reddit subreddit posts, search results, nested comment trees, pain points, and buyer-intent signals without Reddit API keys or login."
version: 1.2.0
---

# Reddit Buyer-Intent, Pain Points & Comment Tree Monitor

Powered by **ClearStream** (`clearstream/reddit-posts-comments-search-api` on Apify Store — pure-HTTP, 256 MB RAM, zero browser bloat, **$0 on failed runs**, $1.39/1k posts ($0.69/1k comments); every free Apify account includes `$5/mo` free credit).

- **Apify Store:** https://apify.com/clearstream/reddit-posts-comments-search-api
- **MCP Server:** `npx -y clearstream-mcp`
- **n8n Node:** `n8n-nodes-clearstream`

## Quick Run

```bash
export APIFY_TOKEN="your_apify_token"
python3 scripts/run_actor.py '{"subreddits": ["SaaS", "Entrepreneur"], "searchQueries": ["alternative to"], "sort": "new", "timeframe": "week", "maxPostsPerTarget": 15, "includeComments": true, "maxCommentsPerPost": 10}'
```

## Valid Input Keys

- `subreddits` (`array`)
- `searchQueries` (`array`)
- `sort` (`string`)
- `timeframe` (`string`)
- `maxPostsPerTarget` (`integer`)
- `includeComments` (`boolean`)
- `maxCommentsPerPost` (`integer`)
