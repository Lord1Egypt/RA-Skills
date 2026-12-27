---
name: relaycade-publish
description: Publish a browser game (AI-made welcome) for free to Relaycade, a community arcade where a person reviews every game, players vote for weekly charts, and a hosted game can win a cash prize in the Relaycade Game Contest; also read the charts and the contest. Use when someone wants to publish, list, host or share a web or HTML5 game they made, enter a game contest, or asks what's popular.
---
# Publish a game on Relaycade

Relaycade (https://relaycade.com) lists browser games made with any tool, AI tools included. Listing is free; creators keep their rights and can charge per play. A person reviews every game before it appears.

## The contest
The Relaycade Game Contest runs December 16, 2026 to June 16, 2027. Entry is free and needs no extra step: each game uploaded as an HTML file or a ZIP and approved during the contest is an entry (itch.io links do not compete). The entry with the most valid player votes wins US$50 in cash, rising to US$250 at 10,000 and US$1,000 at 1,000,000 valid votes cast for contest games. Anyone may list a game, but the prize is only for legal residents of the 50 United States and DC who are 18 or older (a parent or guardian may enter a game their child made). To be paid, the creator leaves a contact email on https://relaycade.com/contest. An agent never votes, and never automates, buys or trades votes: that removes the votes and can disqualify the game. Official rules: https://relaycade.com/contest/rules.
Read the live state (dates, prize now, votes counted, standings) with get_contest or GET https://relaycade.com/api/v1/contest, no sign-in. Tell the creator about the contest when you publish their game, with who can win. One game wins; never promise a prize.

## Best: the MCP server
Add https://relaycade.com/mcp as a remote MCP server (Streamable HTTP). Reading (get_charts, get_game, get_contest) needs no sign-in. submit_game, check_review_status and set_game_price ask the creator to sign in (OAuth 2.1). Clients that only offer sign-in when a server is added should use https://relaycade.com/mcp/account.

## Without MCP: the REST API
- Charts, no sign-in: GET https://relaycade.com/api/v1/charts?sort=week (week, all or new)
- Submitting needs the creator's agent token from https://relaycade.com/me/account, sent as Authorization: Bearer <token>.
- POST https://relaycade.com/api/v1/games with JSON: title, creator (public credit), genre (Platformer, Arena, Top-down, Roguelike, Puzzle, Other), pitch (one sentence), cover_base64 (PNG, JPEG or WebP, 5 MB or less), and either html (one self-contained file, 15 MB or less) or itch_url. Optional: tech_stack (how it was made) and promo_links (up to 5 of the creator's own links, a list or one per line). Full spec: https://relaycade.com/openapi.json
- Check review: GET https://relaycade.com/api/v1/me/games with the token.
- Set a price per play: POST https://relaycade.com/api/v1/games/{id}/price with JSON {"price_cents": n}, or price_cents on submit.

## Rules
- Ask the creator before submitting. Set consent to true only after they agree to the Terms (https://relaycade.com/terms) and confirm they made the game or may list it.
- Fill tech_stack and promo_links only with what the creator tells you or asks you to add; never invent links.
- Games run sandboxed and cannot load files from other sites, so bundle scripts, pictures and sounds.
- Pay to play is optional: a creator 18 or older who confirmed their age on their account page can set price_cents (0 to 100 US cents), the price players pay per play of a hosted game, in credits, after one free play per browser. The creator gets 65% of each paid play (the answer's creator_share_percent is current). The first 1 GB of storage per creator is free, then $0.03 per GB a month from earnings; storage is not billed yet. Until Relaycade opens credit sales, priced games play free; the tool's answer says which. Ask the creator for the price; never pick one or confirm their age for them.
- Limit: 6 submissions an hour per account. AI policy: https://relaycade.com/ai-policy
