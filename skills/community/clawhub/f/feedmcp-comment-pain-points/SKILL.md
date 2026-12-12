---
name: comment-pain-points
description: Mine real customer pain points, objections, buying questions, and feature requests from public comments on Xiaohongshu, Douyin, WeChat articles, YouTube, and Reddit via FeedMCP.
---

# 评论区用户痛点与需求挖掘 (Comment Pain-Point Mining)

Use the `feedmcp` MCP server (`https://api.feedmcp.com/mcp`) to gather real audience feedback from top posts/videos and cluster actionable insights.

## Workflow

1. **Locate top posts** (1 page each; confirm budget first):
   - Xiaohongshu: `xiaohongshu.notes.search` (`$0.04`)
   - Douyin: `douyin.videos.search` (`$0.02`)
   - YouTube: `youtube.videos.search` (`$0.002`)
   - Reddit: `reddit.posts.search` (`$0.004`)
2. **Pull comments** from top 3–5 relevant items:
   - `xiaohongshu.notes.comments.list` (`$0.02/page`)
   - `douyin.videos.comments.list` (`$0.002/page`)
   - `wechat_mp.articles.comments.list` (`$0.02/page`)
   - `youtube.videos.comments.list` (`$0.002/page`)
   - `reddit.posts.comments.list` (`$0.004/page`)
3. **Synthesize**: Group comments into (a) Top pain points & complaints, (b) Frequent pre-purchase questions, (c) Competitor mentions, and (d) Verbatim quotes suitable for ad/copy hooks.
