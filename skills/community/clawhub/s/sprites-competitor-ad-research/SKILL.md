---
name: competitor-ad-research
description: "Research a competitor's live ads on Meta, Google and LinkedIn: angles, offers, formats and how long ads have run, then turn it into test ideas. Uses the Sprites MCP server."
homepage: https://www.sprites.ai/mcp
---

# Competitor ad research

1. Call `research` with `channel` `unknown` and a `goal` like: "Pull <competitor>'s currently running ads on Meta, Google and LinkedIn. Group by angle and offer, note formats and which ads have run longest."
2. Summarize: their main angles, offers, formats, and longest-running ads (a proxy for winners).
3. Turn it into 3-5 test ideas for the user's own account; offer `create_creative` to draft them.

## Requires the Sprites MCP server

This skill runs through Sprites, a hosted MCP server for ad accounts. Connect it once:

- URL: `https://mcp.sprites.ai/mcp` (streamable HTTP, OAuth sign-in, no API key)
- Setup for Claude, ChatGPT, Cursor, Codex, Gemini and other clients: https://www.sprites.ai/mcp
- Connect the ad accounts inside Sprites (https://www.sprites.ai). If a tool says a channel is not connected, call `account_status` and tell the user which account to connect.

Every change Sprites makes is proposed as an approval and only runs after the user approves it. Never approve on the user's behalf; clients that cannot show the approval card use `approve_change` only after the user confirms.
