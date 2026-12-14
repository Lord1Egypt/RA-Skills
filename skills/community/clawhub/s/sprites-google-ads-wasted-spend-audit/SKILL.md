---
name: google-ads-wasted-spend-audit
description: "Find and cut wasted Google Ads spend: search terms that never convert, keywords that cost without leads, and budget on losing campaigns, then queue negatives and budget moves for approval. Uses the Sprites MCP server."
homepage: https://www.sprites.ai/mcp
---

# Google Ads wasted spend audit

1. Call `optimize` with `channel` `google_ads`, `today` set to today's date, and a `goal` like: "Audit the last 30 days for wasted spend: search terms with spend and no conversions, keywords above 2x target CPA, campaigns limited by budget while others overspend. Queue negatives and budget moves as approvals."
2. Present the findings as a short table: item, spend, conversions, recommended action.
3. Point the user to the approval cards; nothing changes until they approve.
4. For one follow-up edit (add one negative, pause one keyword), call `change` with that single edit.

## Requires the Sprites MCP server

This skill runs through Sprites, a hosted MCP server for ad accounts. Connect it once:

- URL: `https://mcp.sprites.ai/mcp` (streamable HTTP, OAuth sign-in, no API key)
- Setup for Claude, ChatGPT, Cursor, Codex, Gemini and other clients: https://www.sprites.ai/mcp
- Connect the ad accounts inside Sprites (https://www.sprites.ai). If a tool says a channel is not connected, call `account_status` and tell the user which account to connect.

Every change Sprites makes is proposed as an approval and only runs after the user approves it. Never approve on the user's behalf; clients that cannot show the approval card use `approve_change` only after the user confirms.
