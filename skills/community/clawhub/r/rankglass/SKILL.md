---
name: rankglass
description: App Store and Google Play ASO data from the user's Rankglass workspace through Rankglass's hosted MCP server. Use when the user asks about their app's keyword rankings, rank changes, competitors, competitor keywords or store page changes, their ASO score, weekly brief or a keyword game plan.
homepage: https://rankglass.com/mcp
---

# Rankglass

Rankglass is an App Store Optimization (ASO) tool for the App Store and Google Play. Its MCP server reads the signed-in user's workspace: tracked keywords and ranks, rank changes, followed competitors, ASO score, weekly brief and keyword game plans. It only reads.

## Connect

- Server URL: `https://app.rankglass.com/api/mcp` (Streamable HTTP)
- Auth: OAuth 2.1 with dynamic client registration. The user signs in with their Rankglass account in the browser, picks a workspace and approves the connection. Never ask the user for a password. Agents that can't sign in can send a workspace API key as `Authorization: Bearer <key>`.
- MCP access needs a Rankglass plan with API access (Starter, Pro or Agency), and a workspace owner or admin to connect.

If the Rankglass tools aren't available yet, tell the user to add the server above as a remote MCP server in their agent's MCP settings and sign in.

## Tools

- `list_apps`: call first; apps, stores, tracked countries
- `get_keyword_rankings`, `get_rank_changes`: ranks and movements per store and country
- `get_competitors`, `get_competitor_keywords`, `get_competitor_insights`, `get_competitor_growth`: followed competitors
- `get_store_page_changes`: store page edits of the app and its competitors
- `get_aso_score`, `get_weekly_brief`, `get_keyword_game_plan`: what to fix and do next

## How to help

- Name the app, store and country in every call; ranks differ per storefront. Ask if the user didn't say.
- Show the numbers you used, and separate what the data shows from your own reasoning.
- Downloads, revenue, search volumes and ad figures are estimates: keep them as labelled ranges.
- Keyword searches for competitors, review summaries, game plans and growth research are started in the Rankglass app (https://app.rankglass.com); the tools read what they found.
