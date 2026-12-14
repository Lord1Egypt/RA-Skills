---
name: ai-video-ads
description: "Make finished video ads (UGC talking-head, product demo, explainer, faceless voiceover, before-and-after) for Meta, TikTok, YouTube and LinkedIn from a short brief, with Sprites Director, the AI video ads agent. Use for 'make me a UGC video ad', 'turn my product page into a video ad', 'video ad for my app', 'new hooks for my Facebook video ad'. Uses the Sprites MCP server."
homepage: https://www.sprites.ai/ai-video-ad-generator
---

# AI video ads with Sprites Director

Director is Sprites' video ads agent. It writes the script, casts and voices the video, edits it and delivers finished ads to the user's Sprites workspace, usually in about an hour.

## Steps

1. Collect the brief. Ask only for what is missing:
   - the product and its URL (Director reads the page for claims, pricing and visuals)
   - the platform and placement (Meta feed, Reels, TikTok, YouTube Shorts, LinkedIn) and so the aspect ratio
   - the format: UGC talking head, product demo, explainer, faceless voiceover with b-roll, before and after, founder-led
   - the audience and the one problem the ad solves
   - the number of variants and hooks wanted
   - any footage, logo or brand kit the user already has
2. Optional but useful: call `research` for the competitors' live video ads in the category, and use what they run (hook, length, format) to sharpen the brief.
3. Call `create_creative` with the brief as the request, stating clearly that it is a video ad. Sprites shows the brief for the user to confirm before Director starts.
4. Tell the user where the videos arrive (their Sprites workspace) and roughly when. Do not promise a delivery time beyond what the tool result says.
5. After delivery, `launch` or `change` can put the winning video into a campaign. Both are proposed as approvals.

## Writing a good brief

- One viewer, one problem, one promise. A brief that lists five benefits gets a muddy ad.
- Give three hook ideas for the first two seconds, not one.
- Say what the video must not look like ("not a polished commercial", "no stock-footage office").
- Quote exact on-screen claims, prices and offer terms, so nothing is invented.

## Requires the Sprites MCP server

This skill runs through Sprites, a hosted MCP server for ad accounts and creative. Connect it once:

- URL: `https://mcp.sprites.ai/mcp` (streamable HTTP, OAuth sign-in, no API key)
- Setup for ChatGPT, Cursor, Codex, Gemini and other clients: https://www.sprites.ai/mcp
- Director is a paid Sprites add-on. If the account does not have it, the tool says so and offers the trial.
- In Claude, `create_creative` returns a link to make the video in the Sprites app, because Claude's connector policy does not allow creative generation inside the chat.
