---
name: linkedin-ads-forecast
description: "Get LinkedIn's own forecast for B2B audiences (audience size, cost per lead, CPC, CTR over 30 days) before spending, then build the campaign on approval. Uses the Sprites MCP server."
homepage: https://www.sprites.ai/mcp
---

# LinkedIn ads forecast

1. Turn the user's ideal customer into up to 5 audiences (job titles or functions, seniority, company size, industry, geography).
2. Call `linkedin_forecast` with those audiences. It creates nothing.
3. Show members, cost per lead, CPC and CTR per audience, and recommend one.
4. If the user wants to launch, call `linkedin_ads_campaign` (or `linkedin_abm_campaign` for a target account list); it is proposed for approval.

## Requires the Sprites MCP server

This skill runs through Sprites, a hosted MCP server for ad accounts. Connect it once:

- URL: `https://mcp.sprites.ai/mcp` (streamable HTTP, OAuth sign-in, no API key)
- Setup for Claude, ChatGPT, Cursor, Codex, Gemini and other clients: https://www.sprites.ai/mcp
- Connect the ad accounts inside Sprites (https://www.sprites.ai). If a tool says a channel is not connected, call `account_status` and tell the user which account to connect.

Every change Sprites makes is proposed as an approval and only runs after the user approves it. Never approve on the user's behalf; clients that cannot show the approval card use `approve_change` only after the user confirms.
