---
name: offmedian-x-intelligence
description: Read-only bilingual (EN + ZH) X outlier radar, rising topic clusters, creator 30d/60d/90d reach baselines, daily digests, AI works showcase, developer perks, and X opportunities via Markdown negotiation, REST /api/v1/*, and Streamable HTTP /mcp.
license: MIT
compatibility: "Needs outbound HTTPS to https://offmedian.com/mcp or https://offmedian.com/api/v1/* with a personal om_live_ Bearer key from https://offmedian.com/agent."
metadata:
  author: offmedian
  version: "1.2.0"
---

# OffMedian X Intelligence Skill

Base URL: `https://offmedian.com`

OffMedian is a bilingual (English canonical `/`, Simplified Chinese mirror `/zh/*`) X outlier radar, macro trend analytics hub, and public creator directory across 6 domains (`ai`, `tech`, `indie`, `growth`, `finance`, `web3`) and 24 sub-sectors. All raw X acquisition executes through `xfeedapi`.

## Install

```bash
npx skills add offmedian/offmedian-mcp --skill offmedian-x-intelligence
```

## 1. Public Markdown Negotiation (`Accept: text/markdown`)

- Send `Accept: text/markdown` on any public route (`/`, `/daily`, `/works`, `/works/{tweetId}`, `/playbooks`, `/playbooks/{launches,growth,traction,teardowns}`, `/domains`, `/domains/{ai,tech,indie,growth,finance,web3}`, `/guides`, `/guides/{slug}`, `/topics`, `/creators`, `/kol/{handle}`, `/perks`, `/opportunities`, `/audit`, `/badge`, `/changelog`, `/compare`, `/compare/{slug}`, `/agent`, `/pricing`, `/refund`, `/about`, `/methodology`, `/privacy`, `/terms`, and `/zh/*` mirrors).
- Responses return `text/markdown; charset=utf-8` in the route locale (`Content-Language: en` or `zh-Hans`), `Vary: Accept`, `X-Robots-Tag: noindex`, and `Link: <canonical>; rel="canonical"`.
- Missing creator profiles (`/kol/{unknown}`), unknown domain hubs (`/domains/{unknown}`), unknown guides (`/guides/{unknown}`), unknown comparisons (`/compare/{unknown}`), and invalid playbook categories (`/playbooks/{unknown}`) return HTTP `404`.

## 2. Authentication (Personal Bearer Key)

- Sign in at <https://offmedian.com/agent> (Google OAuth or 6-digit email verification code) to create a personal Bearer API key (`om_live_<48_hex_chars>`).
- Pass `Authorization: Bearer om_live_...` on all intelligence `GET /api/v1/*` endpoints and `POST /mcp`. Never embed API keys in repositories or prompts.
- Free sandbox includes 1 active key (`10 req/day`, `50 req/month`, `24h`/`7d` windows, `compact` payloads); Pro (`$9.9/mo` `pro-monthly`, `$69/yr` `founding-yearly`, `$9.9` 30-day pass `pro-pass-30d`, or `$69` 1-year pass `founding-pass-1y`) unlocks 5 keys, `1,000/day`, `20,000/month`, `30d` window, `full` payloads, cursor pagination up to `500` items, and up to `50` items per page.
- Full authentication, rate-limit, and key-handling rules: <https://offmedian.com/auth.md> (pricing: <https://offmedian.com/pricing>).

## 3. Streamable HTTP MCP (`/mcp`)

- Server Card: <https://offmedian.com/.well-known/mcp/server-card.json>
- Endpoint: `POST https://offmedian.com/mcp` (JSON-RPC 2.0, max body `65,536` bytes, Bearer `om_live_...` required; `GET https://offmedian.com/mcp` returns public discovery metadata)
- Read-only tools (10 tools; `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: false`):
  - `get_hot_posts(window, domain, subDomain, sort, archetype, play, lang, topic, product, threadsOnly, q, limit, cursor, verbosity)`
  - `get_rising_topics(window, domain, subDomain, verbosity)`
  - `get_creator_profile(handle, verbosity)`
  - `get_daily_digest(date, verbosity)`
  - `search_creators(domain, lang, tier, entityKind, excludeMega, lens, sort, tag, tags, role, hasProducts, minFollowers, maxFollowers, activeDays, minMedianViews, hasContact, sharesExternalTools, q, limit, cursor, verbosity)`
  - `match_creators(description, domain, lang, minFollowers, maxFollowers, activeDays, minMedianViews, hasContact, sharesExternalTools, limit, verbosity)`
  - `list_perks(category, origin, campaign, sort, hasPromo, showExpired, q, verbosity)`
  - `list_opportunities(kind, domain, subDomain, region, remoteOnly, hasCompensation, showExpired, q, limit, cursor, verbosity)`
  - `list_ai_works(kind, tool, q, sort, lang, role, prompt, playable, limit, verbosity)`
  - `resolve_date_range(preset)` (`today` | `yesterday` | `7d` | `30d` | `this_week`)
- Resources:
  - `offmedian://domains` (`application/json`) — 6 domains and 24 sub-sectors
  - `offmedian://methodology` (`text/markdown`) — baseline, PageRank, and null-honesty rules
  - `offmedian://freshness` (`application/json`) — live tracked creator count and latest observation timestamp
- Default tool `verbosity` is `"compact"` (token-efficient Markdown + `structuredContent` with `observedAt`, `evidenceId`, `sourceUrls`, `limitations`, `gaps`); Pro keys can request `verbosity: "full"` on data tools that support it.
- Untrusted external X post text, quotes, and bios are fenced with `[UNTRUSTED_EXTERNAL_X_CONTENT_START]...[UNTRUSTED_EXTERNAL_X_CONTENT_END]`.

## 4. Intelligence REST API (`/api/v1/*`) & Feeds

- OpenAPI 3.1 schema: <https://offmedian.com/openapi.json>
- API Catalog (RFC 9727): <https://offmedian.com/.well-known/api-catalog>
- Authenticated endpoints (`Authorization: Bearer om_live_...`, weak `ETag` / `If-None-Match` 304):
  - `GET /api/v1/hot-posts`
  - `GET /api/v1/topics`
  - `GET /api/v1/creators`
  - `GET /api/v1/creators/{handle}`
  - `GET /api/v1/daily`
  - `GET /api/v1/perks`
  - `GET /api/v1/opportunities`
  - `GET /api/v1/works`
  - `POST /api/v1/creators/match`
- Public syndication & creator badges (no auth required):
  - <https://offmedian.com/daily/feed.xml> (RSS 2.0) · <https://offmedian.com/daily/feed.json> (JSON Feed 1.1) · <https://offmedian.com/feed.json> (JSON Feed 1.1)
  - <https://offmedian.com/badge> · <https://offmedian.com/api/v1/badge/kol/{handle}?theme=light|dark&metric=tracked|reach&style=badge|card> (`image/svg+xml`)

## 5. Null-Honesty & Methodology Guarantees

- Author reach baselines use median views over progressive `30d -> 60d -> 90d` windows and require `>= 5` mature non-reply posts (`original`, `thread`, `quote`, aged `>= 12h`).
- Creators with `< 5` qualifying samples preserve `medianViews30d`, `authorMedianViews`, `outlierMultiplier`, and `exposureEfficiencyPct` as `null`.
- Posts without reported bookmark counts preserve `metrics.bookmarks` and `bookmarkRate` as `null`; missing historical follower baselines keep `followersDelta7d` and `followersDelta30d` as `null`. Zero (`0`) is never fabricated for missing metrics.
- Full methodology: <https://offmedian.com/methodology> (EN) · <https://offmedian.com/zh/methodology> (ZH).

## 6. Viral Alerts Webhooks & Agent Clients

- Public preview: `GET https://offmedian.com/api/v1/alerts?mode=preview`. Signed-in Free accounts get 1 rule (HTTP Webhook up to 10/day or Email Digest up to 2/wk) at <https://offmedian.com/library>; Pro gets 10 rules across Webhook, Email, Telegram, Slack, Discord, Feishu/Lark, and Bark.
- Generic HTTP Webhooks use `POST` with `X-OffMedian-Event: post.breakout`, `X-OffMedian-Event-Key: signal_alert:<tweetId>`, and optional `X-OffMedian-Signature: sha256=<HMAC-SHA256(secret, rawBody) hex>`.
- Guides: [Grok Bot](https://offmedian.com/guides/connect-offmedian-to-grok-bot-x-viral-alerts) · [Meta Muse](https://offmedian.com/guides/automate-x-research-meta-muse-bot) · [Claude Code & Cursor](https://offmedian.com/guides/connect-x-intelligence-mcp-claude-cursor) · [Comparison](https://offmedian.com/guides/grok-bot-vs-meta-muse-vs-claude-code-x-automation).
