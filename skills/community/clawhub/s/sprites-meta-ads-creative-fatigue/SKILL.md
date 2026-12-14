---
name: meta-ads-creative-fatigue
description: "Spot fatigued Meta ads (rising frequency, falling CTR, climbing CPA), explain which creatives to rotate, and draft replacement copy. Uses the Sprites MCP server."
homepage: https://www.sprites.ai/mcp
---

# Meta ads creative fatigue check

1. Call `analyze` with `channel` `meta_ads` and a `goal` like: "Which active ads show fatigue over the last 14 days versus the prior 14: frequency above 3, CTR down, CPA up? Rank by spend."
2. For the top fatigued ads, call `create_creative` with `channel` `meta_ads` to draft 3 new primary texts and headlines in the same angle.
3. If the user wants to pause or swap, call `change` (one edit) or `optimize` (several); each change waits for approval.

## Requires the Sprites MCP server

This skill runs through Sprites, a hosted MCP server for ad accounts. Connect it once:

- URL: `https://mcp.sprites.ai/mcp` (streamable HTTP, OAuth sign-in, no API key)
- Setup for Claude, ChatGPT, Cursor, Codex, Gemini and other clients: https://www.sprites.ai/mcp
- Connect the ad accounts inside Sprites (https://www.sprites.ai). If a tool says a channel is not connected, call `account_status` and tell the user which account to connect.

Every change Sprites makes is proposed as an approval and only runs after the user approves it. Never approve on the user's behalf; clients that cannot show the approval card use `approve_change` only after the user confirms.
