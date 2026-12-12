---
name: audit-prospect
description: Build a client-ready social media audit of a prospect brand or creator using Buzzlytics data, benchmarked against competitors, and publish it as a shareable page. Use when the user says things like "audit @brand's TikTok", "prep a pitch for <brand>", "how does <brand> compare to <competitors> on Instagram", "make a prospect audit", "I have a sales call with <brand> tomorrow", or "turn this into something I can send the client".
---

# Prospect audit

Produce a short, honest audit of one public account (the prospect) against up to 5 competitors, then publish it with `create_audit_page` and hand the user the link.

## Before you start

Ask only for what is missing. You need:
- The prospect's handle and platform (TikTok, Instagram Reels, YouTube Shorts, X, Facebook). If the user gives a brand name, ask for the handle rather than guessing.
- Competitors (0 to 5 handles). If the user has none, offer to proceed with the prospect alone. Do not pick competitors yourself unless the user asks you to suggest some, and then confirm the list before pulling data.
- Who the audit is prepared for (brand name) and prepared by (the user's agency or name).
- Optional: a proposal (what the user wants to sell, price, timeline) and a contact email or booking link. Only include a price the user gives you.

## Steps

1. Call `whoami` once to confirm the account and remaining credits.
2. Call `lookup_creator` for the prospect with `include_posts: true`.
   - If `found` is false or `stale` is true, tell the user and offer `refresh_creator`. Say it spends 1 Buzzlytics credit. Only call it after the user agrees.
3. Call `compare_accounts` with the prospect plus the competitors (2 to 8 accounts total). Handle missing or stale accounts the same way as step 2.
4. Call `get_top_posts` for the prospect (`sort: "views"`, `limit: 10`) and, if useful, `sort: "engagement"`. Do the same for the strongest competitor when a content comparison matters.
5. Write the analysis in chat first:
   - Where the prospect leads and trails (avg views, median views, engagement rate, posting volume), using the `leader` block from `compare_accounts`.
   - What the top posts have in common (format, hook, length, topic) based on captions and stats. Say when a pattern is a guess.
   - 3 to 6 concrete opportunities. Each is one action the brand could take, tied to a number you pulled.
6. Show the user the draft summary and opportunities. Ask if they want changes and whether to include a proposal.
7. Call `create_audit_page` with `prepared_for`, `prepared_by`, `subject`, `competitors`, `headline` (one-line verdict: strength first, then the gap, with a real number), `summary`, `opportunities` (each with an `evidence` tile: `value`, `label`, and the `post_id` of the proving post when there is one), and `proposal` / `contact_email` / `cta_url` only if the user supplied them.
8. End with the `url` from the result, on its own line, and one sentence on what the client will see.

## Guardrails

- Cite the snapshot date. Every number comes from a snapshot (`snapshotAt`). Say "as of <date>" in the summary and flag stale data.
- Public engagement only. Views, likes, comments and shares measure attention. Never claim sales, revenue, ROI, conversions or audience demographics that the data does not contain.
- Never invent numbers, prices, rates, or results. If a metric is missing, say so.
- Never promise outcomes ("this will double your views"). Frame opportunities as tests.
- Engagement rate is a 0 to 1 fraction in the data. Show it as a percentage.
- The audit page is public to anyone with the link. Tell the user before publishing if it includes contact details.
- Finish with the shareable link. If publishing failed, say why and keep the draft in chat.
