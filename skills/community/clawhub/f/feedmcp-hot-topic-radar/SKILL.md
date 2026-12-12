---
name: hot-topic-radar
description: Scan live hot search trends across Douyin, Weibo, Bilibili, Zhihu, Kuaishou, and TikTok, then cross-validate rising keywords with Ocean Engine Index and WeChat Index using FeedMCP. Always show cost preview before calling paid endpoints.
---

# 跨平台爆款选题雷达 (Hot Topic Radar)

Use the `feedmcp` MCP server (`https://api.feedmcp.com/mcp`) to produce a structured daily/weekly topic shortlist for content teams.

## Workflow

1. **Estimate cost first**: Call free `find` / `describe` if prices are uncertain. Typical 6-platform hot-list scan costs `$0.012` (`6 × $0.002`).
2. **Pull live hot lists**:
   - `douyin.trends.list` (`$0.002`)
   - `weibo.trends.list` (`$0.002`)
   - `bilibili.trends.list` (`$0.002`)
   - `zhihu.trends.list` (`$0.002`)
   - `kuaishou.trends.list` (`$0.002`)
   - `tiktok.trends.list` (`$0.002`)
3. **Deduplicate & rank cross-platform topics**: Highlight topics appearing on 2+ platforms or showing rapid breakout velocity.
4. **Optional deep validation** (confirm budget with user first):
   - `douyin.index.keywords.history` / `douyin.index.keywords.related`
   - `xiaohongshu.pgy.keywords.metrics`
   - `wechat.index.history`
5. **Deliverable**: Output a clean table with topic, platforms covered, suggested angle/hook for Xiaohongshu/Douyin/WeChat, and total USD spent.
