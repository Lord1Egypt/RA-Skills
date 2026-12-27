---
name: agent-reach-cloud
description: Route web search, social posts, video transcripts, comments, creator baselines, trends, hiring signals, and B2B contact lookups through Agent Reach Cloud MCP (https://agent-reach.ai/mcp/).
---

# Agent Reach Cloud

Remote Streamable HTTP MCP: `https://agent-reach.ai/mcp/`
Scoped endpoints (smaller tool context): `/mcp/social`, `/mcp/people`, `/mcp/core`, `/mcp/hiring`.
Auth: prefer browser OAuth 2.1 (PKCE S256). For headless/REST `/v1/*`, use `Authorization: Bearer <API_KEY>` from `https://agent-reach.ai/settings/apikeys`. Never request or print keys in chat.

## Verify first (free)
Call `read({"target":"account"})` before paid tasks. Zero balance is valid to confirm connection. Use `read({"target":"capabilities","platform":"..."})` to inspect endpoints and `price_micro` quotes for free.

## Routing rules
1. **Open web or platform search** → `search(query, platform?)`. Keep the full user query intact. Supports `xiaohongshu`, `douyin`, `bilibili`, `zhihu`, `weibo`, `wechat`, `reddit`, `x`, `youtube`, `tiktok`, `instagram`, `linkedin`, `1688`, `github`, etc.
2. **URL, post, comments, or video transcript** → `read(url, include_comments?, include_transcript?)`.
3. **Saved evidence pagination** → `read(target="e1", offset=...)` ($0 free reread).
4. **Breakout topics** → `trend_scan(keywords, platforms, days?)`.
5. **Creator baseline & 3x outliers** → `creator_inspect(target)` (Xiaohongshu requires 24-hex `user_id`).
6. **B2B decision-maker contact** → `people_resolve(name, company?, domain?)` ($0 if not found).
7. **Hiring velocity & roles** → `hiring_scan(company, keywords?)`.
8. **Raw catalog endpoint** → `call(call_id, route_version, parameters)` after free discovery.

## Billing rules
Pay-as-you-go in micro-USD (`1 USD = 1,000,000`). Single-request empty/failed calls cost `$0`. Live rates: `https://agent-reach.ai/pricing`.
