---
name: video-transcript-breakdown
description: Extract full timestamped video transcripts from YouTube, Reddit, LinkedIn, or Meta ads via FeedMCP and break down pacing, opening hooks, retention transitions, and CTA patterns.
---

# 爆款视频字幕提取与拉片拆解 (Video Transcript Breakdown)

Use the `feedmcp` MCP server (`https://api.feedmcp.com/mcp`) to extract spoken transcripts and reverse-engineer high-retention video scripts.

## Workflow

1. **Fetch metadata + transcript** (confirm cost first; transcripts are `$0.006/call`):
   - YouTube: `youtube.videos.get` (`$0.002`) + `youtube.videos.transcript.get` (`$0.006`)
   - Meta Ads: `meta.ads.get` (`$0.004`) + `meta.ads.transcript.get` (`$0.006`)
   - Reddit / LinkedIn video posts: `reddit.posts.transcript.get` (`$0.006`), `linkedin.posts.transcript.get` (`$0.006`)
2. **Optional audience reaction check**: Call `youtube.videos.comments.list` (`$0.002`) to verify which moments viewers quoted or debated.
3. **Deliverable**: Produce a timestamped script breakdown covering (a) 0–15s hook, (b) narrative beats & transitions, (c) proof points, (d) CTA phrasing, and (e) reusable template for the user's topic.
