---
name: launch-search-campaign
description: "Plan and launch a new Google Ads search campaign from a product or landing page: keyword research, ad groups, responsive search ads, budget, proposed for approval. Uses the Sprites MCP server."
homepage: https://www.sprites.ai/mcp
---

# Launch a Google Ads search campaign

1. Call `research` with `channel` `google_ads` and a `goal` like: "Keyword research for <landing page URL>: high-intent terms, volumes, CPCs, negatives to add."
2. Call `launch` with `channel` `google_ads` and a `goal` describing the campaign: ad groups from the research, responsive search ads, daily budget, location and bidding.
3. Show the proposed structure; it goes live only after the user approves the card.

## Requires the Sprites MCP server

This skill runs through Sprites, a hosted MCP server for ad accounts. Connect it once:

- URL: `https://mcp.sprites.ai/mcp` (streamable HTTP, OAuth sign-in, no API key)
- Setup for Claude, ChatGPT, Cursor, Codex, Gemini and other clients: https://www.sprites.ai/mcp
- Connect the ad accounts inside Sprites (https://www.sprites.ai). If a tool says a channel is not connected, call `account_status` and tell the user which account to connect.

Every change Sprites makes is proposed as an approval and only runs after the user approves it. Never approve on the user's behalf; clients that cannot show the approval card use `approve_change` only after the user confirms.
