---
name: wechat-archive
description: Audit and archive a WeChat Official Account's recent articles with full text, read/like/wow/share stats, and structural content teardown via FeedMCP.
---

# 微信公众号对标拆解与知识库归档 (WeChat Archive)

Use the `feedmcp` MCP server (`https://api.feedmcp.com/mcp`) to retrieve and analyze a WeChat Official Account's historical publishing performance.

## Workflow

1. **List historical articles**: Call `wechat_mp.accounts.articles.list` (`$0.02/page`) to get titles, publish dates, and `mp.weixin.qq.com` URLs.
2. **Confirm batch scope & cost**: Show how many articles will be fetched for stats/full text (`$0.02` per call each) before continuing.
3. **Fetch engagement & full text**:
   - `wechat_mp.articles.stats` (`$0.02`) — reads, likes, wows, shares, comments
   - `wechat_mp.articles.get` (`$0.02`) — clean full text for top-performing pieces
4. **Deliverable**: Rank articles by read/engagement ratio, break down winning headline patterns and structure, and optionally save clean Markdown files.
