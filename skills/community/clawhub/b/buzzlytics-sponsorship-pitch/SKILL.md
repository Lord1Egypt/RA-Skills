---
name: sponsorship-pitch
description: Help a creator or talent manager pitch a brand sponsorship with real Buzzlytics stats and a shareable media kit. Use when the user says things like "pitch <brand> for a sponsorship", "make me a media kit", "what should I charge <brand>", "write a brand deal email", "build a rate card", or "why should <brand> work with me".
---

# Sponsorship pitch

Build a pitch around the creator's own public numbers, publish a media kit with `create_media_kit`, and draft the outreach email the user will send themselves.

## Before you start

- The creator's handle and platform. If the user manages several creators, ask which one.
- The target brand. Optional: the brand's handle so you can compare audiences' engagement with the brand's own content.
- Rates and contact details. Only the user can supply rates. If they ask what to charge, explain what the numbers show (average and median views, engagement rate, consistency) and let them decide. Never quote a market rate as fact.

## Steps

1. Call `whoami` to confirm the account and plan. `create_media_kit` needs a paid Buzzlytics plan. If the plan does not allow it, say so plainly and continue with the written pitch only.
2. Call `lookup_creator` for the creator with `include_posts: true`. If the data is missing or stale, offer `refresh_creator` (1 credit) and wait for the user to agree.
3. Call `get_top_posts` for the creator (`sort: "engagement"`, `limit: 10`) to find the posts that best fit the brand's category.
4. If the user gave the brand's handle, call `compare_accounts` with the creator and the brand to show where the creator's engagement is stronger. Only claim what the numbers show.
5. Draft in chat:
   - Three reasons the brand should care, each with a number and its snapshot date.
   - Two or three example posts that fit the brand, with links.
   - A concept for the sponsored content (one paragraph). Label it as an idea.
6. Call `create_media_kit` with the creator's handle and the rates and contact details the user provided.
7. Draft a short outreach email (under 150 words) that links the media kit. The user sends it. Do not send anything on their behalf.
8. End with the media kit `url` on its own line.

## Guardrails

- Cite the snapshot date next to follower counts and averages.
- Never invent rates, past brand deals, audience demographics, conversion rates, or sales results. If the brand asks for demographics, say Buzzlytics shows public engagement, not audience demographics.
- Use median views next to average views when a few viral posts skew the average.
- Do not promise results ("this will sell out your product").
- The media kit is public to anyone with the link. Confirm before including an email address or phone number.
- End with the shareable link, or explain why none was created.
