---
name: weekly-ads-report
description: "Write a weekly cross-channel paid ads report (spend, conversions, CPA, ROAS, what changed and why) across Google, Meta, LinkedIn, TikTok, Reddit and Microsoft Ads, and optionally schedule it. Uses the Sprites MCP server."
homepage: https://www.sprites.ai/mcp
---

# Weekly ads report

1. Call `analyze` with `channel` `all` and a `goal` like: "Last 7 days versus the 7 before, by channel: spend, conversions, CPA, ROAS. Name the three biggest movers and the likely cause."
2. Write the report as: headline numbers, a per-channel table, three movers with causes, next actions.
3. To get it every week, call `schedule_task` with the same goal and the user's preferred day and time.

## Requires the Sprites MCP server

This skill runs through Sprites, a hosted MCP server for ad accounts. Connect it once:

- URL: `https://mcp.sprites.ai/mcp` (streamable HTTP, OAuth sign-in, no API key)
- Setup for Claude, ChatGPT, Cursor, Codex, Gemini and other clients: https://www.sprites.ai/mcp
- Connect the ad accounts inside Sprites (https://www.sprites.ai). If a tool says a channel is not connected, call `account_status` and tell the user which account to connect.

Every change Sprites makes is proposed as an approval and only runs after the user approves it. Never approve on the user's behalf; clients that cannot show the approval card use `approve_change` only after the user confirms.
