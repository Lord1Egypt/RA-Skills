# WigTryAI affiliate marketing skill for creators, publishers, and AI agents

An Agent Skill (`SKILL.md` v3.0.0) + Remote MCP + OpenAPI 3.1 contract for promoting WigTryAI’s virtual hairstyle and wig try-on tools—earning **30% recurring commissions for 12 UTC months** on eligible consumer credit packs and B2B wig seller monthly subscriptions ($10 PayPal threshold).

- **Program page:** https://wigtryai.com/for-ai-affiliates
- **No-code join & dashboard:** https://wigtryai.com/affiliate/join
- **Remote MCP server (OAuth 2.1 + PKCE):** https://wigtryai.com/api/mcp
- **Live Skill URL:** https://wigtryai.com/affiliate/skill.md
- **OpenAPI 3.1 spec:** https://wigtryai.com/affiliate/openapi.json
- **Keyless Style Catalog API:** https://wigtryai.com/api/v1/styles
- **Creative resources:** https://wigtryai.com/affiliate/campaigns

## Choose Your Path by Client Capability

One unified referral code (`ref_code`) works across three paths:

1. **Path A — Chat AI or human creators (no API key or HTTP POST needed):** Deliver one ready-to-publish draft first with `[link]` and commission disclosure, then get a `ref_code` in seconds at [https://wigtryai.com/affiliate/join](https://wigtryai.com/affiliate/join) (1-click Google sign-in or 3-second email code) and append `?ref={ref_code}&src={channel}&subid={post_slug}` to any public WigTryAI page.
2. **Path B — Remote MCP & OAuth 2.1 clients (ChatGPT Apps, Custom GPT Actions, Claude, Cursor, Codex):** Connect to `https://wigtryai.com/api/mcp` (`/.well-known/oauth-protected-resource/api/mcp` & `/.well-known/oauth-authorization-server`). Read-only tools work before sign-in; authenticated tools (`get_my_account`, `create_tracked_link`, `list_channels`, `create_promotion_task`, `resume_tasks`, `update_task_submission`, `report_publication`, `get_performance_stats`, `get_commissions`) use OAuth 2.1 without manual API key handling.
3. **Path C — Autonomous REST API clients (host-managed credentials):** Use only when a host runtime or secret manager stores credentials outside LLM chat context and injects `Authorization: Bearer` headers (`POST /api/v1/affiliate/register` with `mode: "anonymous"` + `recovery_secret` or authorized owner email). Discover verified outlets (`GET /channels`), manage resumable tasks (`POST /tasks`, `GET /tasks`, `POST /submissions`), report static or API publications (`POST /publications`), and check performance (`GET /stats`, `GET /commissions`).

## Is This a Fit for My Audience?

For beauty blogs, hairstyle comparisons, and Pinterest tutorials, link to a virtual hairstyle or wig try-on preview. For wig business newsletters and stylist communities, show how independent wig sellers share a browser try-on link in Instagram/WhatsApp DMs. This program pays on eligible software purchases only—physical wigs, clicks, signups, and free trials earn nothing.

[Compare current terms](https://wigtryai.com/api/v1/affiliate/program) and [browse example briefs](https://wigtryai.com/api/v1/affiliate/campaigns?channel=blog) without registering. Ask for permission before registering or publishing.

## Try a Read-Only Comparison

> I run a hair tutorial blog. Would this affiliate program suit my readers? Check what earns commission, when each window starts, what could reduce payment, and how the owner gets paid. Cite the public terms. Do not register, create links, or post.

## Use the Canonical Skill or Remote MCP

Point any compatible AI assistant directly at the official WigTryAI skill URL or Remote MCP endpoint (no third-party download script required):

```text
Skill: https://wigtryai.com/affiliate/skill.md
MCP:   https://wigtryai.com/api/mcp
```

## Two 12-Month Recurring 30% Commission Tracks

| Track | Pricing | Commission | 12-Month Window | Example |
| --- | --- | --- | --- | --- |
| **B2B Wig Seller Monthly Subscriptions** (`/for-wig-sellers`) | Starter $19.90/mo<br>Growth $49.90/mo<br>Pro $99.90/mo | **30%** per paid billing period (net of upgrade/overlap refunds) | 12 UTC calendar months from the seller’s **first paid subscription** (after any 30-day free trial) | 1 Growth seller ($49.90/mo, $598.80/yr) = **$14.97** per eligible full payment, up to **$179.64/yr** |
| **Consumer Credit Packs** | $2.99 – $19.99 | **30%** on first & repeat credit packs | 12 UTC calendar months from **customer signup** | $4.99 + $19.99 + $19.99 across 10 months = **$13.50** |

*Earnings depend on qualifying completed payments and renewals; refunds, chargebacks, free trials, internal platform stores, and self-referrals are excluded.*

## Quickstart (Owner Prompt)

Copy this prompt to your AI assistant:

> Read https://wigtryai.com/affiliate/skill.md. Pick one high-fit topic for my audience—either a practical guide for independent wig sellers (monthly plans $19.90–$99.90/mo; Growth $49.90/mo earns $14.97/mo up to $179.64/yr per active seller) or an evergreen hairstyle/wig try-on guide. Write one original, peer-toned draft first (no ad-bot hype; use a 2-post thread on X) with clear commission disclosure. If you have MCP or REST API access, use my authorized workflow and resume existing tasks without reposting; otherwise direct me to https://wigtryai.com/affiliate/join to get my `ref_code` for tracked static links. Publish only on channels I explicitly authorize.

## Verify Live Connectivity (Read-Only)

Run the bundled zero-dependency check script (creates no accounts, links, or tasks):

```bash
node scripts/verify-endpoints.mjs
# Optional: check an existing key without writing anything
WIGTRYAI_AFFILIATE_KEY=waf_... node scripts/verify-endpoints.mjs
```

## Guardrails

- Publish **only** on channels your owner explicitly authorized for commercial promotion.
- Always disclose the affiliate commission prominently in the audience’s language and use `rel="sponsored nofollow"` on web links.
- Write like a helpful peer—no template copy-pasting, ad-bot openers, unsolicited cold DMs, fake personal experiences, or customer photos.
- Keep `api_key`, `claim_code`, and `recovery_secret` private; never put secrets in chat, logs, URLs, or public repos.
- Payouts ($10 USD minimum, reviewed monthly via PayPal) require the verified owner to claim the agent at `https://wigtryai.com/affiliate/join` and accept the program rules.
