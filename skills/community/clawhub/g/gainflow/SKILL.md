---
name: gainflow
description: "Gainflow web data API: scrape pages and PDFs, search the web, map and crawl sites, watch pages for changes, look up brands and KYB/MCC, check account credits."
version: "1.0.5"
metadata:
  openclaw:
    requires:
      env:
        - GAINFLOW_API_KEY
      bins:
        - curl
    primaryEnv: GAINFLOW_API_KEY
    envVars:
      - name: GAINFLOW_API_KEY
        required: true
        description: "Gainflow API key (gf_live_...). Create one at https://app.gainflow.ai/api-keys. The Free plan gives 1,000 credits a month."
    homepage: https://gainflow.ai
---

# Gainflow

Gainflow delivers live web data to builders and AI agents through a single REST API (`https://api.gainflow.ai`), official TypeScript, Python and Go SDKs, webhooks, and a hosted MCP server (`https://mcp.gainflow.ai/mcp`).

Use this skill when the user needs live web data: current prices, stock and listings read from store and marketplace pages, JavaScript pages and PDFs, every URL on a site or a whole section of it, brand logos, colors, fonts and `DESIGN.md`, KYB and MCC checks, or watching a page for changes. Every call is billed in credits, so the skill also reads the Gainflow account's own credit balance and usage.

- **Docs:** https://docs.gainflow.ai
- **OpenAPI:** `https://api.gainflow.ai/openapi.json` (also `https://api.gainflow.ai/openapi.yaml`)
- **Pricing:** `https://gainflow.ai/pricing`; live plans and packs at `GET https://api.gainflow.ai/v1/billing/prices` (no key)
- **API Base URL:** `https://api.gainflow.ai`
- **Hosted Logo CDN (Clearbit drop-in):** `https://img.gainflow.ai/{domain}?token=gf_pub_...` with your free publishable token from https://app.gainflow.ai/api-keys (100,000 requests a month on Free with a link to `https://gainflow.ai`, no link needed on paid plans)
- **Hosted MCP Server (Streamable HTTP, OAuth 2.1 + Bearer):** `https://mcp.gainflow.ai/mcp` (listed in the official MCP Registry as `ai.gainflow/mcp`)
- **Support:** hello@gainflow.ai

## What you need: account, key and cost

- **A Gainflow account and API key.** Sign in at https://app.gainflow.ai, create a key at https://app.gainflow.ai/api-keys and set it as `GAINFLOW_API_KEY`. This skill reads no other secret. Only the logo image URL uses a second value, a publishable `gf_pub_` token from the same page, made to be visible in web pages.
- **Gainflow is a paid service with a free start.** The Free plan gives 1,000 credits a month, at 20 requests a minute. Paid plans start at $19 a month for 15,000 credits. Every call in this skill spends credits from the account behind the key, at the prices in section 5; `GET /v1/account/balance` (0 credits) shows what is left.
- **What leaves the machine.** Each call sends the URL, query or domain you ask about, with the key, to `https://api.gainflow.ai` over HTTPS. Logo images come from `https://img.gainflow.ai`. The skill ships no code, it is this one file. The SDKs (`gainflow-ai` on npm, `gainflow` on PyPI) and the MCP server in sections 3 and 4 are optional.

## Pick the call by the job

Each job names the REST call and, in brackets, the same tool on the hosted MCP server.

- **Current facts that live on a page** (prices, stock, listings, auctions, posts, reviews, tables, contact details), or any URL the user gives: `POST /v1/scrape` (`scrape_url`). It renders JavaScript pages in a browser when needed and reads PDFs.
- **Store, marketplace or catalog questions** ("cheapest...", "auctions ending today", "homes under $400k"): read the site's own search results page with `POST /v1/scrape` (its search URL with the user's query) instead of searching the web. Open single offers the same way when you need their details.
- **Finding which pages exist** (articles, docs, company sites, news): `POST /v1/search` (`search_web`), then scrape the results that matter. Search snippets can be days or months old, so never answer price, stock, availability or "right now" questions from snippets alone.
- **Every URL on one site:** `POST /v1/map` (`map_site`). **Many known URLs:** `POST /v1/batches`, then `GET /v1/batches/{batch_id}` (`create_batch`, `get_batch`). **A whole site or section by following links:** `POST /v1/crawl`, then `GET /v1/crawls/{crawl_id}` (`create_crawl`, `get_crawl`).
- **Logos, brand colors, fonts, `DESIGN.md`, KYB and MCC codes:** `POST /v1/brands/lookup` or `GET /v1/brands/{domain}` (`lookup_brand`); `POST /v1/brands/batch` (`lookup_brands_batch`) for up to 25 domains.
- **Watching a page and reporting what changes:** `POST /v1/monitors` (`create_monitor`) works in 1 call with `{ url, prompt }` (auto-configures the best watching strategy and returns live `observed` values immediately), or pass `dry_run: true` to preview `proposed_monitor`, `observed`, and ranked `targets` first (10-minute cache reused on create for 0 extra credits). `GET /v1/monitor-recipes` (`list_monitor_recipes`) and `POST /v1/monitor-recipes/{id}/resolve` (`resolve_monitor_recipe`) cover ready setups. A monitor checks on a schedule and spends credits on every check until it is deleted, so confirm the interval with the user and show a monitor before deleting it.
- **Where alerts and job results go:** pass `destination_ids` (webhooks, email addresses, Slack channels and Telegram chats from `GET /v1/destinations`) when creating a monitor, crawl or batch. Destinations are set up in the Gainflow console or over REST, not through MCP tools.
- **Credits and plan:** `GET /v1/account/balance` (`get_account_balance`). **Past charges:** `GET /v1/account/usage` (`get_account_usage`).

## 1. Authentication

All API endpoints accept either an API key (`gf_live_*`) or a WorkOS OAuth 2.1 JWT in the `Authorization` header:

```bash
export GAINFLOW_API_KEY="gf_live_..."
```

Check that the key works and how many credits the account has left (0 credits; it returns the plan, the available credits and the account's capabilities, nothing else):

```bash
curl -sS https://api.gainflow.ai/v1/account/balance \
  -H "Authorization: Bearer $GAINFLOW_API_KEY"
```

Pass `Idempotency-Key: <unique-id>` on paid `POST` endpoints (`/v1/scrape`, `/v1/map`, `/v1/search`, `/v1/brands/lookup`, `/v1/brands/batch`) to safely retry without double-charging credits (24 h window; reusing a key with a different payload returns `409 CONFLICT`). Paid endpoints also return `meta.credits_remaining` and the `X-Credits-Remaining` header.

## 2. Quickstart with `curl`

### Read a page, search the web, list a site's URLs

```bash
# One page or PDF as clean Markdown plus its links (1 credit)
curl -sS -X POST https://api.gainflow.ai/v1/scrape \
  -H "Authorization: Bearer $GAINFLOW_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://gainflow.ai/pricing","formats":["markdown","links"]}'

# Web search with a category preset (2 credits)
curl -sS -X POST https://api.gainflow.ai/v1/search \
  -H "Authorization: Bearer $GAINFLOW_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"query":"Fastify Node.js documentation","category":"developer","limit":5}'

# Every URL found on a site (1 credit)
curl -sS -X POST https://api.gainflow.ai/v1/map \
  -H "Authorization: Bearer $GAINFLOW_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://docs.gainflow.ai","limit":100}'
```

### Brand lookup, `DESIGN.md` and KYB/MCC audit

```bash
# Structured brand + UI styleguide + KYB/MCC/NAICS/PKD audit (5 credits, KYB audit included; 30-day cache)
curl -sS -X POST https://api.gainflow.ai/v1/brands/lookup \
  -H "Authorization: Bearer $GAINFLOW_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"domain":"stripe.com","include":["styleguide","kyb"]}'

# The same lookup as ready DESIGN.md Markdown, printed to the terminal (5 credits, KYB audit included)
curl -sS "https://api.gainflow.ai/v1/brands/linear.app?include=styleguide&format=design_md" \
  -H "Authorization: Bearer $GAINFLOW_API_KEY"
```

These calls print to the terminal. Save a result only where the user asks, and ask before replacing a file that already exists.

A logo needs no API call: put the image URL in the page with the publishable token from https://app.gainflow.ai/api-keys, for example `https://img.gainflow.ai/stripe.com?size=128&theme=dark&token=YOUR_PUBLISHABLE_TOKEN` (Clearbit drop-in). Without a token it answers `401`. Never put the private `gf_live_` key in an image URL.

### Watch a page for changes (worked alert example)

Write a `prompt` that names both what to watch and when to alert. Pass `dry_run: true` to inspect the live `observed` values and monthly credit estimate first (cached 10 minutes so saving right after costs 0 extra credits), or omit `dry_run` to create the monitor in 1 call:

```bash
# Preview what Gainflow will watch (1 credit; nothing saved)
curl -sS -X POST https://api.gainflow.ai/v1/monitors \
  -H "Authorization: Bearer $GAINFLOW_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://gainflow.ai/pricing",
    "prompt": "Alert when the Starter plan price changes",
    "interval_sec": 86400,
    "dry_run": true
  }'

# Create the monitor (0 extra credits within 10 min of dry_run; 30 credits/month daily)
curl -sS -X POST https://api.gainflow.ai/v1/monitors \
  -H "Authorization: Bearer $GAINFLOW_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://gainflow.ai/pricing",
    "prompt": "Alert when the Starter plan price changes",
    "interval_sec": 86400,
    "destination_ids": ["DESTINATION_ID"]
  }'
```

## 3. Connect the hosted MCP server

The same calls are available as tools at `https://mcp.gainflow.ai/mcp` (Streamable HTTP; browser OAuth 2.1 or `Authorization: Bearer $GAINFLOW_API_KEY`). Connect it in OpenClaw, Claude Code, Grok Build, Codex, OpenCode or ChatGPT:

```bash
# OpenClaw
openclaw mcp add gainflow --url https://mcp.gainflow.ai/mcp --transport streamable-http --auth oauth
openclaw mcp login gainflow

# Claude Code
claude mcp add --transport http gainflow https://mcp.gainflow.ai/mcp
```

- `scrape_url`: a URL or PDF as Markdown, metadata, images, CSS `parse`, LLM `extract`, or a browser render.
- `map_site`: sitemap and link discovery on a domain.
- `search_web`: search a web index (snippets can be days or months old) with domain, freshness and `category` filters, optionally reading the top 5 results.
- `lookup_brand`, `lookup_brands_batch`: brand logos, UI styleguide tokens (JSON or `format: "design_md"`), firmographics and the KYB/MCC/NAICS audit.
- `create_batch`, `get_batch`, `cancel_batch`: up to 1,000 URLs scraped asynchronously, with cursor pagination and instant cancel.
- `create_crawl`, `get_crawl`, `cancel_crawl`: a recursive crawl with depth, path, subdomain and query filters.
- `create_monitor`, `list_monitors`, `get_monitor`, `update_monitor`, `delete_monitor`: 1-call scheduled page monitors (`url`, optional `prompt`, or `dry_run: true` preview; explicit `parts`, `extract_schema`, `when`, and `destination_ids`), returning live `observed` values on create and get.
- `run_monitor`, `list_monitor_events`: an immediate check, and the recorded history of changes.
- `list_monitor_recipes`, `resolve_monitor_recipe`: the 11 ready monitor setups, and a site, page URL, @handle or owner/repo turned into watch URLs with live `observed` values and a monthly credit estimate.
- `list_destinations`: connected Slack channels, email addresses, Telegram chats and webhooks with their IDs, channel names and status (optional `type` filter).
- `get_account_balance`, `get_account_usage`: remaining credits and the ledger of past charges.

## 4. Official SDKs (TypeScript & Python)

Both SDKs (0.5.0 or later for monitor `parts`, `when` and `destination_ids`) read `GAINFLOW_API_KEY` from the environment automatically and retry transient `408`/`429`/`502`/`503`/`504` responses with backoff.

### TypeScript / JavaScript (`gainflow-ai`)

```bash
npm install gainflow-ai
```

```ts
import GainflowClient from "gainflow-ai"

const gf = new GainflowClient()

const page = await gf.scrape({
  url: "https://gainflow.ai/pricing",
  formats: ["markdown", "links"],
})

const search = await gf.search({
  query: "Fastify Node.js documentation",
  category: "developer",
  limit: 5,
})

const brand = await gf.brands.get("stripe.com", {
  include: ["styleguide", "kyb"],
})

// Preview first with dry_run: true, or create in 1 call (returns live observed values)
const monitor = await gf.monitors.create({
  url: "https://gainflow.ai/pricing",
  prompt: "Alert when the Starter plan price changes",
  interval_sec: 86400,
  destination_ids: ["DESTINATION_ID"],
})
```

### Python (`gainflow` - sync & async)

```bash
pip install gainflow
```

```python
from gainflow import GainflowClient

with GainflowClient() as gf:
    page = gf.scrape("https://gainflow.ai/pricing", formats=["markdown", "links"])
    results = gf.search("Fastify Node.js documentation", category="developer", limit=5)
    brand = gf.brands.get("stripe.com", include=["styleguide", "kyb"])
    monitor = gf.monitors.create(
        url="https://gainflow.ai/pricing",
        prompt="Alert when the Starter plan price changes",
        interval_sec=86400,
        destination_ids=["DESTINATION_ID"],
    )
```

For async code use `async with AsyncGainflowClient() as gf: await gf.scrape(...)`.

## 5. Endpoints, Cache Defaults & Credit Rules

- **One page, SPA or PDF:** `POST /v1/scrape`. 24 h default cache (`max_age_sec: 86400`). `1` credit (live, cache hit, or a page that answered blocked, 403 or 404); `2` credits for more complex pages, picked automatically; `0` credits only if the site never answers; `+4` credits for `extract`; `+1` credit per page for PDF `ocr` (auto up to 20 pages, force up to 50). `proxy: "basic"` caps a page at `1` credit, and `GET /v1/scrape/estimate` prices a URL for free. `change_tracking: true` also says what changed on the page since the account's last read of it, with a line-by-line diff, at no extra credits.
- **Web search:** `POST /v1/search`. 15 min default cache (`max_age_sec: 900`). `2` credits (live or cache hit; Markdown excerpts up to `2,000` characters with `published_at`, optional `language`, `max_snippet_chars` and `category`; snippets come from an index and can be old), `+1` credit per result read with `scrape_options` (max 5).
- **Brand, UI styleguide, `DESIGN.md`, KYB/MCC/NAICS:** `GET /v1/brands/{domain}`, `POST /v1/brands/lookup`, `POST /v1/brands/batch`. 30-day default cache (`max_age_sec: 2592000`). 5 credits, KYB audit included: Brand + Styleguide (pass `format=design_md` for raw `text/markdown` `DESIGN.md`) and, with `include=styleguide,kyb`, NAICS 2022, PKD 2025, SIC, MCC + risk tier, ToS/refund compliance and a verbatim quote.
- **Hosted Logo CDN:** `GET https://img.gainflow.ai/{domain}?token=gf_pub_...` (`GET /v1/brands/{domain}/logo`). 0 credits, from the plan's monthly logo quota (100,000 requests on Free, 1M Starter, 5M Growth, 25M Scale), publishable token required, edge cached (`size`, `theme=light|dark`, `greyscale=true`, `format`, `fallback=lettermark|404`). Free with a backlink to `https://gainflow.ai`; attribution-free from `$19/mo`.
- **URLs on a domain:** `POST /v1/map`. `1` credit; returns the sitemap and internal URLs it found.
- **2-1,000 known URLs:** `POST /v1/batches`, then `GET /v1/batches/{batch_id}?cursor=`. Async queue, `1` credit per answered URL (`2` for more complex pages), `proxy`, `max_age_sec`, `destination_ids` for `batch.completed`, cursor-paginated items, instant `/cancel`.
- **A recursive crawl:** `POST /v1/crawl`, then `GET /v1/crawls/{crawl_id}?cursor=`. Async, `1` credit per answered page (`2` for more complex pages); `max_pages` is a hard cap on the charge; `max_depth`, `include_paths`, `exclude_paths`, `allow_subdomains`, `ignore_query_parameters`, `proxy`, `max_age_sec`, `destination_ids` for `crawl.completed`, cursor-paginated pages.
- **A page watched for changes:** `POST /v1/monitors`, `GET/PATCH/DELETE /v1/monitors/{id}`, `POST /v1/monitors/{id}/run`, `GET /v1/monitors/{id}/events`. `1` credit per check, including the first one (`2` for more complex pages), `+1` when a monitor with a `prompt` finds a change; `parts` (up to 30 CSS targets with `anchor_text` auto-heal), `when`, `prompt`, `source_type`, `interval_sec` 300-604800, `destination_ids`; events `baseline`, `changed`, `part_missing`, `error`. Older `diff_mode` (`text`, `json` with `parse`, `semantic`) still works.
- **Push notifications:** `POST /v1/webhooks`, then `GET /v1/webhooks/{webhook_id}/deliveries`. `0` credits. Signed `X-Gainflow-Signature: t=<ts>,v1=<hex>` (HMAC-SHA256), up to 7 attempts over about 13 h. Email addresses, Slack channels and Telegram chats: `/v1/destinations` and `POST /v1/telegram-links`; account alerts (`credits.low`, `credits.depleted`, `payment.failed`) go to destinations that list them in `alerts`.
- **Balance, usage, results, billing:** `GET /v1/account/balance`, `/v1/account/usage`, `/v1/results/{id}`, `/v1/billing/summary`, `/v1/billing/prices`. `0` credits.

### Best Practices for Agents

1. **Check the balance before a large job** - `GET /v1/account/balance` costs nothing. A request with no credits left returns `402` with the code `INSUFFICIENT_CREDITS`; tell the user instead of retrying. Stop retrying a URL that keeps answering 403 or a block page: each answer costs a credit.
2. **Take advantage of the built-in demand cache** - `/v1/scrape` caches for **24 h (`max_age_sec: 86400`)**, `/v1/search` caches for **15 min (`max_age_sec: 900`)**, and `/v1/brands/*` caches for **30 days (`max_age_sec: 2592000`)**. Cache hits return in <25 ms at the base price (`1` credit for scrape, `2` credits for search, `5` credits for brands) whatever the page. Pass `max_age_sec: 0` (or `refresh: true` on brands) whenever you explicitly need a fresh live fetch. To re-read your own previous response for `0` credits, use `GET /v1/results/{result_id}`.
3. **Narrow `/v1/search` with `category`** - `research` keeps results to papers, `developer` to code and docs, `news` defaults `freshness` to `month`, and `pdf` adds `filetype:pdf` to the query. Your own `include_domains` or `freshness` override the preset, and the search still costs `2` credits.
4. **Pass `zdr: true` (Scale and Enterprise plans)** for sensitive URLs or queries so Gainflow skips all caching and retention. Check `GET /v1/account/balance` (`capabilities.zdr`: `"none"` | `"optional"` | `"always"`) before setting `zdr: true`; lower plans return `403 FORBIDDEN`.
5. **Prefer CSS `parse`, `include_selectors`, and `exclude_selectors` over LLM `extract`** when page structure is known - CSS operations cost `0` extra credits and run deterministically in milliseconds.
6. **Use `render_js: true` only for JS-heavy SPAs, `wait_for_selector`, `actions`, or `screenshot` (`screenshot_full_page`)** - plain `POST /v1/scrape` already switches to a browser when a page comes back as an empty JavaScript shell.
7. **Choose `country: "PL"` or `"US"`** when geo-localized content matters.
8. **Use `/v1/batches` or `/v1/crawl` for >5 pages** instead of sequential `/v1/scrape` loops, and paginate large results with `next_cursor`.
9. **Handle `RFC 9457` errors (`application/problem+json`)**: check `code` (`UNAUTHORIZED`, `FORBIDDEN`, `FREE_STEALTH_LIMIT_REACHED`, `SITE_NOT_SUPPORTED`, `INSUFFICIENT_CREDITS`, `RATE_LIMITED`, `VALIDATION_ERROR`, `CONFLICT`, `UPSTREAM_FAILED`) and honor `Retry-After` on `429`/`503`.

## 6. Verifying Webhook Signatures

Every delivery sends `X-Gainflow-Signature: t=<unix_sec>,v1=<hmac_sha256_hex>` computed as `HMAC-SHA256(secret, "${t}.${rawBody}")`. Reject timestamps older than 5 minutes and compare signatures in constant time.
