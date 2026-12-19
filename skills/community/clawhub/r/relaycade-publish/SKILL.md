---
name: relaycade-publish
description: Publish a browser game (AI-made welcome) to Relaycade, a free community arcade where a person reviews every game and players vote for weekly charts; also read the charts. Use when someone wants to publish, list, host or share a web or HTML5 game they made, or asks what's popular.
---
# Publish a game on Relaycade

Relaycade (https://relaycade.com) lists browser games made with any tool, AI tools included. Listing is free; creators keep their rights. A person reviews every game before it appears.

## Best: the MCP server
Add https://relaycade.com/mcp as a remote MCP server (Streamable HTTP). Reading needs no sign-in. submit_game and check_review_status ask the creator to sign in (OAuth 2.1). Clients that only offer sign-in when a server is added should use https://relaycade.com/mcp/account.

## Without MCP: the REST API
- Charts, no sign-in: GET https://relaycade.com/api/v1/charts?sort=week (week, all or new)
- Submitting needs the creator's agent token from https://relaycade.com/me/account, sent as Authorization: Bearer <token>.
- POST https://relaycade.com/api/v1/games with JSON: title, creator (public credit), genre (Platformer, Arena, Top-down, Roguelike, Puzzle, Other), pitch (one sentence), cover_base64 (PNG, JPEG or WebP, 5 MB or less), and either html (one self-contained file, 15 MB or less) or itch_url. Full spec: https://relaycade.com/openapi.json
- Check review: GET https://relaycade.com/api/v1/me/games with the token.

## Rules
- Ask the creator before submitting. Set consent to true only after they agree to the Terms (https://relaycade.com/terms) and confirm they made the game or may list it.
- Games run sandboxed and cannot load files from other sites, so bundle scripts, pictures and sounds.
- Limit: 6 submissions an hour per account. AI policy: https://relaycade.com/ai-policy
