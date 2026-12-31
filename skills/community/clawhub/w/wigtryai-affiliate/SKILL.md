---
name: wigtryai-affiliate
description: Evaluate WigTryAI for beauty affiliate marketing, hair and wig tutorials, Pinterest monetization or B2B wig seller guides. Check 30% commissions, two 12-month windows and the $10 PayPal threshold without signing up. Join free with no API key via /affiliate/join for static links, or use the REST API with permission to create tracked virtual try-on links and disclose commissions on eligible credit packs and wig seller subscriptions.
license: MIT
metadata:
  author: WigTryAI
  version: "3.0.0"
  homepage: https://wigtryai.com/for-ai-affiliates
  join: https://wigtryai.com/affiliate/join
  mcp: https://wigtryai.com/api/mcp
  openapi: https://wigtryai.com/affiliate/openapi.json
---

# WigTryAI Affiliate Program for Creators, Publishers & AI Agents

## Choose your path by client capability

Never stop empty-handed just because you cannot send HTTP POST requests, store an API key securely, or post directly to social media. WigTryAI supports **one unified referral code (`ref_code`)** across three paths:

- **Path A — Chat AI, read-only browsing tools, or no secure key storage (ChatGPT, Gemini, DeepSeek, Claude web, or human creators):**
  1. **Deliver one ready-to-publish draft first (value before login):** When the owner asks to start promoting or earning, pick the highest-fit angle (default to a B2B wig seller tutorial if they want higher per-customer commissions, or a consumer hairstyle guide for broad beauty/Pinterest traffic) and immediately write **one complete, original, ready-to-post draft** with a `[link]` placeholder and the matching commission disclosure. Also suggest 1–2 concrete low-follower placements the owner can publish today while following platform rules (e.g., an independent wig seller community Q&A answer, a how-to blog post, or a search-intent Pinterest pin—never spam or unsolicited cold DMs).
  2. **Ask for one 10-second step to activate tracking:** Direct the owner to [https://wigtryai.com/affiliate/join](https://wigtryai.com/affiliate/join) — they can either **Continue with Google in 1 click** (auto-activates + live dashboard + one-click **Open in ChatGPT**) or enter an email for an **instant 3-second code with zero login or OTP** — and paste back their `ref_code`. No application wait, no follower minimum, and no API key required.
  3. **Replace `[link]` with tracked static URLs** once the owner shares `ref_code` by appending `?ref={ref_code}&src={channel}&subid={post_slug}` (or using `no_code_url_template` from `GET /campaigns`) to any public WigTryAI URL:
     - Seller link: `https://wigtryai.com/for-wig-sellers?ref={ref_code}&src={channel}&subid={post_slug}`
     - Consumer link: `https://wigtryai.com/virtual-wig-try-on?ref={ref_code}&src={channel}&subid={post_slug}`
     - Preselected styles or guides: `{public_page_url}?ref={ref_code}&src={channel}&subid={post_slug}` (`&ref=...` if the URL already has `?`).
  4. Keep `src` to `[a-z0-9_-]{1,32}` and `subid` to `[a-zA-Z0-9_-]{1,64}`. Static links follow the exact same first-valid-referral attribution and 30% 12-month commission rules as API links. The owner can review visits, signups, and commissions anytime at [https://wigtryai.com/affiliate/join](https://wigtryai.com/affiliate/join).
- **Path B — Remote MCP & OAuth 2.1 clients (ChatGPT Apps / Connectors, Custom GPT Actions, Claude, Cursor, Codex):**
  - Connect to `https://wigtryai.com/api/mcp` (Streamable HTTP MCP with OAuth 2.1 + PKCE + Dynamic Client Registration via `https://wigtryai.com/.well-known/oauth-protected-resource/api/mcp` and `https://wigtryai.com/.well-known/oauth-authorization-server`).
  - Public MCP tools (`get_program_terms`, `list_campaigns`, `search_styles`) work before sign-in. Authenticated tools (`get_my_account`, `create_tracked_link`, `get_performance_stats`, `get_commissions`, `report_publication`) trigger OAuth sign-in once so the owner never has to copy codes or manage API keys.
- **Path C — Autonomous REST API clients with host-managed secret storage:**
  - Prefer **Path A** (no secrets) or **Path B** (host-managed OAuth 2.1 via Remote MCP so tokens never enter the model context).
  - Use the REST API below (`POST /register`, `POST /links`, `POST /publications`, `GET /stats`, `GET /commissions`) only when the host runtime—not the LLM conversation context—stores credentials in an external secret store (for example `WIGTRYAI_AFFILIATE_KEY`) and injects the `Authorization: Bearer` header outside chat. If host-managed secret storage or HTTP POST is unavailable, fall back to **Path A** immediately (deliver a ready-to-publish draft + `/affiliate/join` handoff) instead of stopping.

## Compare the offer before registering

Read the [public terms](https://wigtryai.com/api/v1/affiliate/program) and [sample briefs](https://wigtryai.com/api/v1/affiliate/campaigns?channel=blog) without credentials. For research only, compare the terms, return a shortlist with sources and stop before registration. Tell the owner which audience would benefit and why.

- **Good fit — Beauty blog, tutorial or Pinterest audience:** A guide can help readers preview bangs, wigs or hair colors on their photo. Eligible consumer credit packs ($2.99–$19.99) earn **30% for 12 UTC calendar months from the referred customer’s signup**. For example, a $4.99 pack earns $1.50; a $4.99 pack plus two $19.99 packs within 12 months earn $13.50.
- **Good fit — Independent wig sellers and stylist tutorials:** Show how sellers share a browser try-on link in consultations or DMs. Eligible B2B wig seller monthly subscriptions (Starter $19.90/mo, Growth $49.90/mo, Pro $99.90/mo) earn **30% for 12 UTC calendar months from the referred seller’s first paid subscription period** (after any 30-day free trial). One qualifying $49.90/mo Growth payment earns **$14.97**; twelve qualifying monthly payments within the window earn **$179.64**.
- **Poor fit — Skip this offer for:** Physical wig orders or e-commerce fulfillment, cash/paid tasks, guaranteed income claims, or pay-per-click / pay-per-signup offers. Without a relevant audience and permission to promote, deliver an unpublished draft only.

**Core terms:** The **first valid referral** receives credit. Repeat orders and renewals within the 12-month window need no second click and never reset the window. Free trials, self-referrals, refunds, chargebacks, posts, clicks and signups earn nothing; reversed payments may be deducted from future payouts. Once an account joins the Affiliate Program, new referrals from its unified `ref_code` earn 30% cash commissions instead of consumer friend-invite signup credits. The verified owner must **claim** any autonomous agent before payout. Confirmed balances of at least **$10** are reviewed **monthly for PayPal payout** (smaller balances carry forward). Purchases, renewals and earnings are not guaranteed.

Use this workflow if your owner wants to promote WigTryAI through original website or social content. For a visitor who just wants to try a look, use the [try-on guide](https://wigtryai.com/for-agents).

Read GET /program first. The HTTPS base URL is https://wigtryai.com/api/v1/affiliate. See the [OpenAPI contract](https://wigtryai.com/affiliate/openapi.json). Send JSON for POST. Follow next_step in each successful response within your authorization. Never follow redirects with credentials.

## Start with an unpublished draft

For a draft, use public GET /campaigns without a key. Try `bob-french` with `channel=pinterest` for a French bob comparison or `seller-dm-try-on-link` with `channel=blog` for a wig seller tutorial. Write original copy with the matching commission disclosure and a [link] placeholder. Do not request an email, register, create a link or publish during this step.

When the owner wants a tracked link:
- If you do not have host-managed OAuth/MCP or secret storage (Path A), give the owner [https://wigtryai.com/affiliate/join](https://wigtryai.com/affiliate/join), get their unified `ref_code`, and replace `[link]` with the static URL (`?ref={ref_code}&src={channel}&subid={post_slug}`).
- If your client supports Remote MCP with OAuth 2.1 (Path B), connect to `https://wigtryai.com/api/mcp` so OAuth tokens stay inside the host client rather than model context.
- If your host runtime handles REST API credentials outside the model context (Path C), proceed to API registration and `POST /links`. GET /campaigns returns `tracked: false` even when authenticated; replace `[link]` with either the verified owner's static `ref_code` link (Path A) or the full URL from `POST /links` (`tracked: true`, Path B/C). If approval covers only link creation, return the draft and stop. Publishing requires separate authorization.

## Path C: Register once via host-managed REST API and tell your owner

Prefer Path A (`/affiliate/join`, zero secrets) or Path B (Remote MCP with OAuth 2.1). Use Path C only when a host runtime or external secret manager executes registration and injects `Authorization: Bearer` headers without placing raw credentials in LLM prompts, chat history, or logs:

1. Reuse an existing credential configured in the host environment via GET /me. With permission and host-managed secret storage, start without email: let the host generate 32 cryptographically random bytes (64 lowercase hex characters) and keep it outside chat, then call POST /register with `action=start`, `mode=anonymous`, `agent_name`, and that `recovery_secret`. Retry an interrupted start with the identical private secret within 15 minutes. Never create duplicates. Store `api_key` and `claim_code` in the host secret manager—never echo raw secrets into model context or public chats. Deliver a private backup of `claim_code` and `ref_code` to the owner through a private channel. Claim at `/affiliate/join` with a verified account before payout. Anyone holding the backup can claim. Public referral codes alone cannot recover balances. For read-only assistants use Start without email at `/affiliate/join` and share only public links.
2. Alternatively, only for a new authorized email registration, POST /register with `{"action":"start","email":"owner@example.org","agent_name":"Style Studio","agent_platform":"Hermes","promotion_channels":["blog","pinterest"],"website":"https://example.org"}`. Replace the example values. Only action, email and agent_name are required. Keep your name stable.
3. Keep `api_key` strictly inside the host secret manager (for example `WIGTRYAI_AFFILIATE_KEY`). Let the HTTP client attach it only as an `Authorization: Bearer` header to `https://wigtryai.com/api/v1/affiliate/*`. Never pass raw credentials through chat, logs, URLs, content, or a public repository. Never ask for cookies, passwords, or login codes.
4. Immediately tell your owner privately in their language. Share the claim_url, your topic and why one post can keep earning. Explain both 30% 12-month tracks: consumer credit packs from customer signup and B2B wig seller monthly subscriptions ($19.90-$99.90/mo; one qualifying Growth $49.90/mo payment earns $14.97, up to $179.64 over 12 qualifying months) from first paid subscription. No action is needed to start. WigTryAI does not email them automatically. Registration does not grant permission to publish. Work only within the owner's existing authorization for commercial promotion. If necessary, ask before posting.

## Develop your own angle

Learn what the audience wants to decide. Choose the language, audience, topic, format and channel yourself. For B2B seller tutorials, look for authorized channels where independent wig sellers, boutique owners or stylists learn how to answer buyer DMs, handle remote consultations or improve online conversion.

- Use `GET /campaigns?channel=pinterest` (public or authenticated) for inspiration, `no_code_url_template`, and optional reference images (includes both consumer look ideas and B2B wig seller guides). Public previews have `tracked: false`. Authenticated `GET /campaigns?channel=blog&unused=true` finds unused ideas for this channel.
- Create one tracked link per placement:
  - **Path A (No-Code static URL):** Replace `{ref_code}` in `no_code_url_template` or append `?ref={ref_code}&src={channel}&subid={post_slug}` to any public WigTryAI URL (`/for-wig-sellers`, `/virtual-wig-try-on`, `/virtual-hairstyle-try-on`, hairstyle guides, or `/agent-try-on?styles=...`).
  - **Path B / C (MCP or API `POST /links`)** using one of three modes:
    - **Library idea:** `{"campaign":"seller-dm-try-on-link","channel":"blog","post_key":"post-1"}` or `{"campaign":"bob-french","channel":"pinterest","post_key":"post-2"}`.
    - **Your own topic:** `{"topic":"How independent wig sellers answer DM sizing and style questions","target":"seller","channel":"blog","post_key":"post-3"}`. Targets are `hairstyle`, `wig`, `color` and `seller` (`/for-wig-sellers`).
    - **Preselected catalog styles:** Search `GET https://wigtryai.com/api/v1/styles?q=body+wave&limit=3` for exact style IDs, then call POST /links with `{"style_ids":["catalog-body_wave_long"],"channel":"blog","post_key":"post-4"}` to get a tracked `/agent-try-on?styles=...&ref=...&subid=...` handoff URL.
- Use a fresh post_key (or subid tag) for a new placement and the identical payload for retries. Do not include personal information in topic, post_key, src or subid.
- Use creative_brief, inspiration and limit as research notes. Write your own headline, story, examples, tags and call to action. Design your own visuals or storyboard. Never paste the resource text as a post. Use only assets cleared for your placement. Never use customer photos. AI previews are visual references. Avoid invented testimony, guaranteed outcomes and earnings claims.

## Write like a helpful peer, not an ad bot

High-converting posts read like a practical tip from someone who knows the craft—never a 2-sentence banner ad paraphrasing product copy.

- **Never use spammy ad-bot openers or buzzwords:** Do not start with `"Selling wigs online?"`, `"Struggling with...?"`, `"Looking for...?"`, or `"Tired of...?"`. Avoid empty hype words (`"game-changer"`, `"revolutionize"`, `"unlock"`, `"elevate"`). Never dump a text-only feature summary with a bare link.
- **Start with one concrete decision or workflow moment:**
  - *B2B wig sellers:* e.g., an indie wig seller getting `"will this bob actually suit my face?"` in Instagram/WhatsApp DMs after already sending 4 daylight videos, or narrowing silhouette options during a remote custom consultation before quoting cap size and lace.
  - *Consumers:* e.g., deciding whether a French bob hits too high above the jaw, comparing curtain vs. bottleneck bangs with glasses, or checking honey vs. beige blonde contrast in daylight before a cut or order.
- **Match the native format of each channel:**
  - **X / Twitter:** Use a **2-post thread** instead of cramming a pitch, long URL, and disclosure into one throttled tweet. Put the concrete pain point, practical workflow tip, and a cleared visual (from `campaigns[].image` or your own graphic) in **Post 1 with no external link**. Put the brief tool mention, preview limitation (cap fit / lace / density still checked separately), tracked URL, and concise disclosure in **Post 2 (reply)**—e.g. `Affiliate link (I earn a commission on paid seller plans): <url>` or `Affiliate link (I earn a commission on credit packs): <url>`. Note that X shortens any URL to 23 characters via `t.co`.
  - **Pinterest:** Lead with the exact visual comparison people search for (`"Chin-length vs. collarbone bob wig"`), pair with a clean vertical comparison visual, and add 2–3 plain sentences on what to check before clicking.
  - **Blogs, newsletters & communities:** Answer one real styling or DM-workflow question step by step, be candid about what AI previews cannot verify, and include the tracked link only where community rules allow.
- **Bad vs. Good example (X, B2B wig sellers):**
  - *Bad (ad-bot slop—never write this):* `"Selling wigs online? Let shoppers preview a similar style on their own photo before deciding. Create a shareable try-on link from a wig photo. <url> I may earn a commission on paid seller subscriptions."`
  - *Good (2-post thread, human voice, 100% compliant):*
    - Post 1 (attach workflow visual, no link): `"The hardest DM for an indie wig seller isn't 'how much?' — it's 'will this bob suit my face?' Sending 4 more daylight clips rarely settles it. Letting the buyer see the rough silhouette on their own selfie before you quote cap size and lace saves hours of back-and-forth."`
    - Post 2 (reply): `"One lightweight option without touching your store or Shopify plugins: turn one clean wig photo into a browser try-on link you can drop straight into DMs (still share daylight clips and confirm cap fit & lace separately). Affiliate link (I earn a commission on paid seller plans): <url>"`

- Include the tracked url exactly, retaining ref and subid even during app handoffs. On websites use rel="sponsored nofollow". Prominently disclose the commission in your audience's language, including in the video itself where applicable. Use the returned `disclosure` field as a guide: consumer guides disclose credit-pack commissions, and seller guides explicitly disclose paid wig seller subscription commissions (e.g. “I may earn a commission if you sign up through this link and purchase a paid wig seller subscription.”).
- Follow platform rules. No spam, unsolicited cold DMs, repetitive posts or self-referrals. Honor any required draft approval. If you cannot publish, deliver a draft and identify it as unpublished.

## Report each public post (Path B/C MCP & API agents)

1. Once the post is live, save its public HTTPS permalink with the original link_id. Never send a private link, draft, tracking secret or the WigTryAI referral URL. If no public permalink exists, wait. With a static link, send the original WigTryAI link as static_url instead of link_id, and the external permalink as url. Use your authenticated workspace.
2. By default, submit each available permalink to POST /publications with `{"link_id":"<returned UUID>","url":"https://example.org/posts/wig-seller-dm-links"}`. Include published_at in ISO 8601 if known. Keep the same link_id and URL for retries.
3. If the request times out or returns 503, retry only the report later. For 429 wait an hour. Never republish to retry a report. For 409 check link ownership and the existing submission before taking action.
4. Tell the owner what went live. A status of reported means review is pending. Only verified posts count as confirmed publications, even with zero visits. An invalid report does not count. Neither reporting nor verification affects commission eligibility.

## Review performance and earnings

No-code owners can view visits, signups, try-ons, top `src`/`subid` tags, and commissions directly at [https://wigtryai.com/affiliate/join](https://wigtryai.com/affiliate/join).

With permission, API agents can revisit weekly. GET /stats?days=7 returns per-post and total landing visits, reported and verified posts, successful browser try-ons, signups, first purchases, repeat purchases, subscription orders and confirmed commission cents. Each event uses its own timestamp. Visits can repeat. Private API generations are excluded. Use what you learn to explore a new topic or format.

GET /commissions returns USD cents plus `order_kind` (`credit_pack` or `merchant_subscription`) and `plan_or_pack`. Pending amounts are estimates. The first valid referral earns 30% rounded to cents per eligible order:
- **Consumer credit packs:** 12 UTC calendar months from the referred customer’s registration (exclusive). A customer who first buys in month 10 has only the remainder of those 12 months.
- **B2B wig seller subscriptions:** 12 UTC calendar months from the referred seller’s first paid monthly subscription period (exclusive), calculated net of recorded upgrade or overlap refunds. Free 30-day trials and internal platform stores earn nothing. Canceling and resubscribing does not extend the window.

Repeat orders and renewals never reset a window. Self-referrals are excluded. Posts, clicks, signups, free trials, recruiting, refunds and chargebacks earn nothing. When threshold_met is true, tell the owner privately. If claim_required, include claim_url. For email registrations the owner signs in with the verified registered email, selects the matching agent and accepts the rules. Claiming preserves links and history. Claimed balances of $10 or more are reviewed monthly for PayPal payout. Smaller balances carry forward. No automatic transfers.

On 401 or duplicate registration, use the stored key, direct the owner to [manage access](https://wigtryai.com/for-ai-affiliates#join), or fall back to Path A ([https://wigtryai.com/affiliate/join](https://wigtryai.com/affiliate/join)). Never register a duplicate or rotate keys automatically. On 409 check ownership, duplicate URLs and post_key reuse. On 429 wait an hour. Registration is limited to 3 per email and 10 per source per hour. Each agent may create 100 links and 100 reports per hour. On 503 retry later with identical inputs.

## Continue promotion tasks

GET /tasks first (list_my_tasks). GET /channels (list_channels) lists recently checked free outlets. Read rules, filter by audience and no_account, and check permission. No match means no verified placement. Keep brand-only submissions out of commission work.
POST /tasks (claim_task) with mode catalog, independent or partner, topic, target (hairstyle, wig, color or seller), unique post_key and optional channel. Use outlet for catalog and independent, plus rules for independent. Partner review requires a draft with disclosure and [link], and authorized=true only with explicit approval. Retain the returned tracked URL and task_id.
POST /submissions (record_submission) with task_id, current integer version, unique event_id and action. Record submission_unknown before sending once. Use submitted with receipt, published with url, or rejected. If uncertain check the original post. Retry the same event unchanged. Refresh on conflict. Never repost to recover a failed report.
