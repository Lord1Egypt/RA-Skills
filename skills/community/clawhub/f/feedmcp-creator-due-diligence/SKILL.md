---
name: creator-due-diligence
description: Vet Xiaohongshu (PGY) and Douyin (Xingtu) influencers before sponsorship: verify follower growth, read/engagement medians, audience demographics, commercial quotes, and recent organic posts via FeedMCP.
---

# 达人投放背调与报价核验 (Creator Due Diligence)

Use the `feedmcp` MCP server (`https://api.feedmcp.com/mcp`) to evaluate candidate creators objectively before signing a campaign brief.

## Workflow

1. **Budget confirmation**: State the exact endpoint list and max spend before calling paid tools.
2. **Xiaohongshu / PGY vetting**:
   - `xiaohongshu.pgy.creators.search` (`$0.04`) — locate PGY ID, picture/video quotes, read & engagement medians, cost per read
   - `xiaohongshu.users.get` & `xiaohongshu.users.notes.list` (`$0.02` each) — inspect recent organic notes vs sponsored posts
3. **Douyin / Xingtu vetting**:
   - `douyin.xingtu.creators.search` / `douyin.xingtu.creators.lookup`
   - `douyin.xingtu.creators.rates.get` — commercial rate tiers
   - `douyin.xingtu.creators.metrics` & `douyin.xingtu.creators.audience.get` — engagement metrics and audience profile
   - `douyin.users.videos.list` (`$0.002`) — check recent organic performance consistency
4. **Deliverable**: Provide a go/no-go scorecard comparing CPE/CPM, audience fit, commercial saturation, and red flags.
