---
name: competitor-monitor
description: Track competitor public ads (Meta Ad Library, Google Ads Transparency, TikTok Ads) alongside organic social posting cadence on TikTok, Instagram, X, YouTube, Xiaohongshu, and Douyin via FeedMCP.
---

# 竞品账号与广告素材追踪 (Competitor Monitor)

Use the `feedmcp` MCP server (`https://api.feedmcp.com/mcp`) to monitor competitor ad creatives and organic content strategy.

## Workflow

1. **Ad library audit** (low-cost `$0.004/call`):
   - `meta.advertisers.search` → `meta.advertisers.ads.list` or `meta.ads.search`
   - `google.advertisers.search` → `google.advertisers.ads.list`
   - `tiktok.ads.search` → `tiktok.ads.get`
2. **Organic content audit**:
   - Global: `tiktok.users.videos.list`, `instagram.users.posts.list`, `x.users.posts.list`, `youtube.channels.videos.list`
   - Chinese: `xiaohongshu.users.notes.list`, `douyin.users.videos.list`, `wechat_mp.accounts.articles.list`
3. **Deliverable**: Summarize active ad hooks, landing offers, posting frequency, top-performing organic posts, and notable messaging shifts.
