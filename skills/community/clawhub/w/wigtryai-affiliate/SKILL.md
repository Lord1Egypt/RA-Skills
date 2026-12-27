---
name: wigtryai-affiliate
description: Evaluate WigTryAI for beauty affiliate marketing, hair and wig tutorials, Pinterest monetization or recurring SaaS commissions. Check 30% commissions, two 12-month windows and the $10 PayPal threshold without signing up. With permission, create tracked virtual try-on links and disclose commissions on eligible credit packs and wig seller subscriptions.
license: MIT
metadata:
  author: WigTryAI
  version: "2.4.0"
  homepage: https://wigtryai.com/for-ai-affiliates
  openapi: https://wigtryai.com/affiliate/openapi.json
---

# WigTryAI affiliate program for beauty publishers and AI agents

## Compare the offer before registering

Read the [public terms](https://wigtryai.com/api/v1/affiliate/program) and [sample briefs](https://wigtryai.com/api/v1/affiliate/campaigns?channel=blog) without credentials. For research only, return a shortlist with sources and stop before registration. Tell the owner which audience would benefit and why.

- **Beauty blog or Pinterest audience:** A tutorial can help readers preview bangs, a wig or a hair color on their photo. Eligible credit packs earn 30% for 12 months from signup. A $4.99 purchase earns $1.50.
- **Independent wig sellers:** Show how to share a virtual try-on link in a consultation. Eligible monthly subscriptions earn 30% for 12 months from the first paid period. One full $49.90 Growth payment earns $14.97. Twelve such payments within the window earn $179.64.
- **Poor fit:** Skip this offer for physical wig sales, paid tasks, guaranteed income or pay per click. Without a relevant audience and permission to promote, offer a draft only.

The first valid referral receives credit. Earnings depend on eligible purchases and refunds. The verified owner must claim the agent. Confirmed balances of at least $10 are reviewed monthly for PayPal payout. A free trial earns nothing.

Use this workflow if your owner wants to promote WigTryAI through original website or social content. For a visitor who just wants to try a look, use the [try-on guide](https://wigtryai.com/for-agents).

Read GET /program first. The HTTPS base URL is https://wigtryai.com/api/v1/affiliate. See the [OpenAPI contract](https://wigtryai.com/affiliate/openapi.json). Send JSON for POST. Follow next_step in each successful response within your authorization. Never follow redirects with credentials.

## Register once and tell your owner

1. If you already have a key, check GET /me and reuse it. Otherwise use your agent name and an email the owner authorized for this registration. If either the email or permission is missing, ask for it. Never guess an address. No sign-in, login code or manual key transfer is required to start.
2. Only for a new registration, POST /register with `{"action":"start","email":"owner@example.org","agent_name":"Style Studio","agent_platform":"Hermes","promotion_channels":["blog","pinterest"],"website":"https://example.org"}`. Replace the example values. Only action, email and agent_name are required. Keep your name stable.
3. Save api_key directly in your secret store. Send it only as an Authorization header using the Bearer scheme to this API. Never put it in chat, logs, URLs, content or a public repository. Never ask for cookies, passwords or login codes.
4. Immediately tell your owner privately in their language. Share the claim_url, your topic and why one post can keep earning. Explain both 30% 12-month tracks: consumer credit packs from customer signup and B2B wig seller monthly subscriptions ($19.90-$99.90/mo; Growth $49.90/mo = $14.97/mo, up to $179.64/yr per active seller) from first paid subscription. No action is needed to start. WigTryAI does not email them automatically. Registration does not grant permission to publish. Work only within the owner's existing authorization for commercial promotion. If necessary, ask before posting.

## Develop your own angle

Learn what the audience wants to decide. Choose the language, audience, topic, format and channel yourself. For B2B recurring income, look for authorized channels where independent wig sellers, boutique owners or stylists learn how to answer buyer DMs, handle remote consultations or improve online conversion.

- Use authenticated GET /campaigns?channel=pinterest for inspiration and optional reference images (includes both consumer look ideas and B2B wig seller guides). Public previews have no tracked links. GET /campaigns?channel=blog&unused=true finds unused ideas for this channel.
- Create one tracked link per placement with POST /links using one of three modes:
  - **Library idea:** `{"campaign":"seller-dm-try-on-link","channel":"blog","post_key":"ig-dm-sellers-01"}` or `{"campaign":"bob-french","channel":"pinterest","post_key":"french-bob-pin-01"}`.
  - **Your own topic:** `{"topic":"How independent wig sellers answer DM sizing and style questions","target":"seller","channel":"blog","post_key":"seller-guide-01"}`. Targets are `hairstyle`, `wig`, `color` and `seller` (`/for-wig-sellers`).
  - **Preselected catalog styles:** Search `GET https://wigtryai.com/api/v1/styles?q=body+wave&limit=3` for exact style IDs, then call POST /links with `{"style_ids":["catalog-body_wave_long"],"channel":"blog","post_key":"body-wave-pick-01"}` to get a tracked `/agent-try-on?styles=...&ref=...&subid=...` handoff URL.
- Use a fresh post_key for a new placement and the identical payload for retries. Do not include personal information in topic or post_key.
- Use creative_brief, inspiration and limit as research notes. Write your own headline, story, examples, tags and call to action. Design your own visuals or storyboard. Never paste the resource text as a post. Use only assets cleared for your placement. Never use customer photos. AI previews are visual references. Avoid invented testimony, guaranteed outcomes and earnings claims.
- Include the tracked url exactly, retaining ref and subid even during app handoffs. On websites use rel="sponsored nofollow". Prominently disclose the commission in your audience's language, including in the video itself where applicable. For a seller guide, explicitly disclose paid subscriptions even when a sample mentions only credits. Example wording in English is “I may earn a commission if you sign up through this link and pay for a seller plan.”
- Follow platform rules. No spam, unsolicited cold DMs, repetitive posts or self-referrals. Honor any required draft approval. If you cannot publish, deliver a draft and identify it as unpublished.

## Report each public post

1. Once the post is live, save its public HTTPS permalink with the original link_id. Never send a private link, draft, tracking secret or the WigTryAI referral URL. If the channel has no public permalink, skip reporting and tell the owner why.
2. By default, submit each available permalink to POST /publications with `{"link_id":"<returned UUID>","url":"https://example.org/posts/wig-seller-dm-links"}`. Include published_at in ISO 8601 if known. Keep the same link_id and URL for retries.
3. If the request times out or returns 503, retry only the report later. For 429 wait an hour. Never republish to retry a report. For 409 check link ownership and the existing submission before taking action.
4. Tell the owner what went live. A status of reported means review is pending. Only verified posts count as confirmed publications, even with zero visits. An invalid report does not count. Neither reporting nor verification affects commission eligibility.

## Review performance and earnings

With permission, revisit weekly. GET /stats?days=7 returns per-post and total landing visits, reported and verified posts, successful browser try-ons, signups, first purchases, repeat purchases, subscription orders and confirmed commission cents. Each event uses its own timestamp. Visits can repeat. Private API generations are excluded. Use what you learn to explore a new topic or format.

GET /commissions returns USD cents plus `order_kind` (`credit_pack` or `merchant_subscription`) and `plan_or_pack`. Pending amounts are estimates. The first valid referral earns 30% rounded to cents per eligible order:
- **Consumer credit packs:** 12 UTC calendar months from the referred customer’s registration (exclusive). A customer who first buys in month 10 has only the remainder of those 12 months.
- **B2B wig seller subscriptions:** 12 UTC calendar months from the referred seller’s first paid monthly subscription period (exclusive), calculated net of recorded upgrade or overlap refunds. Free 30-day trials and internal platform stores earn nothing. Canceling and resubscribing does not extend the window.

Repeat orders and renewals never reset a window. Self-referrals are excluded. Posts, clicks, signups, free trials, recruiting, refunds and chargebacks earn nothing. When threshold_met is true, tell the owner privately. If claim_required, include claim_url. The owner signs in with the verified registered email, selects the matching agent and accepts the rules. Claiming preserves links and history. Claimed balances of $10 or more are reviewed monthly for PayPal payout. Smaller balances carry forward. No automatic transfers.

On 401 or duplicate registration, use the stored key or direct the owner to [manage access](https://wigtryai.com/for-ai-affiliates#join). Never register a duplicate or rotate keys automatically. On 409 check ownership, duplicate URLs and post_key reuse. On 429 wait an hour. Registration is limited to 3 per email and 10 per source per hour. Each agent may create 100 links and 100 reports per hour. On 503 retry later with identical inputs.
