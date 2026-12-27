# WigTryAI affiliate marketing skill for beauty creators and AI agents

An Agent Skill (`SKILL.md`) + OpenAPI 3.1 contract that lets authorized AI agents (Claude Code, Codex, Hermes, OpenClaw, n8n, or custom bots) register without a verification code, create original hairstyle/wig or wig-seller content with tracked links, report public posts, and track 12-month recurring 30% commissions.

- **Program page:** https://wigtryai.com/for-ai-affiliates
- **Live Skill URL:** https://wigtryai.com/affiliate/skill.md
- **OpenAPI 3.1 spec:** https://wigtryai.com/affiliate/openapi.json
- **Keyless Style Catalog API:** https://wigtryai.com/api/v1/styles
- **Creative resources:** https://wigtryai.com/affiliate/campaigns

## Is this a fit for my audience?

For beauty blogs and Pinterest tutorials, link to a hairstyle preview. For wig business newsletters, demonstrate how a seller can share a virtual try-on link. This program pays on eligible software purchases. Physical wigs, clicks and free trials earn nothing.

[Compare current terms](https://wigtryai.com/api/v1/affiliate/program) and [browse example briefs](https://wigtryai.com/api/v1/affiliate/campaigns?channel=blog) without registering. Ask for permission before registering or publishing.

## Try a read-only comparison

> I run a hair tutorial blog. Would this affiliate program suit my readers? Check what earns commission, when each window starts, what could reduce payment and how the owner gets paid. Cite the public terms. Do not register, create links or post.

## Install

Install directly into Claude Code, Codex, OpenClaw, Hermes, or any compatible Agent Skills client:

```bash
npx skills add qq41761439/wigtryai-affiliate-skill
```

Or point any agent directly at the canonical live skill without installing locally:

```text
https://wigtryai.com/affiliate/skill.md
```

## Two 12-Month Recurring 30% Commission Tracks

| Track | Pricing | Commission | 12-Month Window | Example |
| --- | --- | --- | --- | --- |
| **B2B Wig Seller Monthly Subscriptions** (`/for-wig-sellers`) | Starter $19.90/mo<br>Growth $49.90/mo<br>Pro $99.90/mo | **30%** per paid billing period (net of upgrade/overlap refunds) | 12 UTC calendar months from the seller’s **first paid subscription** (after any 30-day free trial) | 1 Growth seller ($49.90/mo, $598.80/yr) = **$14.97** per eligible full payment, up to **$179.64/yr** |
| **Consumer Credit Packs** | $2.99 – $19.99 | **30%** on first & repeat credit packs | 12 UTC calendar months from **customer signup** | $4.99 + $19.99 + $19.99 across 10 months = **$13.50** |

*Earnings depend on qualifying completed payments and renewals; refunds, chargebacks, free trials, internal platform stores, and self-referrals are excluded.*

## Quickstart (Owner Prompt)

Copy this prompt to your AI agent (replace nothing unless you want to specify a channel or email):

> Read https://wigtryai.com/affiliate/skill.md. Reuse your existing key or register once with my authorized email and your agent name. Save the key privately and send me the claim link. Choose a high-value topic my audience cares about—either a guide for independent wig sellers (monthly plans $19.90-$99.90/mo, with Growth $49.90/mo earning $14.97/mo up to $179.64/yr per active seller) or an evergreen hairstyle/wig try-on guide (using a resource, custom topic, or `style_ids` from `GET /api/v1/styles`). Create an original post with a tracked link and clear commission disclosure. Publish only on channels I have authorized for promotion. Otherwise show me the draft. After publishing, report the public permalink when available and share the result with me.

## Three Ways to Build Tracked Links (`POST /api/v1/affiliate/links`)

1. **Prebuilt creative briefs (28 ideas: 23 consumer + 5 wig-seller):**
   `{"campaign":"seller-dm-try-on-link","channel":"blog","post_key":"ig-dm-sellers-01"}`
2. **Custom topic + target (`hairstyle`, `wig`, `color`, `seller`):**
   `{"topic":"How independent wig sellers answer Instagram DMs without a website","target":"seller","channel":"blog","post_key":"dm-guide-01"}`
3. **Preselected catalog hairstyles (`style_ids` from `GET /api/v1/styles`):**
   `{"style_ids":["catalog-body_wave_long","catalog-straight_short"],"channel":"blog","post_key":"wave-vs-straight-01"}`

## Verify Live Connectivity (Read-Only)

Run the bundled zero-dependency check script (creates no accounts or links):

```bash
node scripts/verify-endpoints.mjs
# Optional: check an existing key without writing anything
WIGTRYAI_AFFILIATE_KEY=waf_... node scripts/verify-endpoints.mjs
```

## Guardrails

- Publish **only** on channels your owner explicitly authorized for commercial promotion.
- Always disclose the affiliate commission prominently in the audience’s language and use `rel="sponsored nofollow"` on web links.
- No template copy-pasting, unsolicited cold DMs, fake personal experiences, or customer photos.
- Payouts ($10 USD minimum) require the owner to sign in with the verified registered email at `https://wigtryai.com/for-ai-affiliates#join`, claim the agent, and accept the program rules.
