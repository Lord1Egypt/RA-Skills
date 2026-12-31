---
name: renidly
description: Use when building against, integrating, debugging, or answering questions about the Renidly B2B professional-data APIs (Data API incl. Workforce, Live API, Email API, Phone API) — authentication, endpoints, parameters, response shapes, pagination, credits, batch jobs, identifiers, or choosing which endpoint to call. Also use to answer "what's my balance / credits / tier / rate limit" or to read the Renidly tier ladder. When writing code or building an integration in ANY language, use this skill to choose and drive the official Renidly SDK (Python or Node) — see `sdks.md`.
metadata:
  openclaw:
    requires:
      env:
        - RENIDLY_API_KEY
    primaryEnv: RENIDLY_API_KEY
    envVars:
      - name: RENIDLY_ENTERPRISE_KEY
        required: false
        description: Enterprise workspace key, only for reading an Enterprise workspace balance.
---

# Renidly API

## Overview

**Renidly is the identity and enrichment layer for B2B professional data.** It lets teams resolve, search, enrich, and verify professional identities — people, organizations, institutions, skills, professional activity, job opportunities, business email, and phone numbers — through a set of authenticated HTTP APIs.

Renidly exposes **four complementary data products** (plus Account & Credits). They authenticate with the **same API key**, share the **same response envelope**, and draw from the **same credit balance**, so you can mix them freely in one integration.

| Product | Base path | Use it for |
|---------|-----------|-----------|
| **Data API** | `https://renidly.com/api/data/v1` | Query a clean, deduplicated dataset of professional records by stable IDs or rich filters. Fast, consistent, queryable at scale. Includes async batch enrichment and Workforce (monthly headcount, hiring, attrition, talent flows, market indexes). See `data-api.md`. |
| **Live API** | `https://renidly.com/api/v2` | Resolve a single subject (person, organization, opportunity, activity) or run a discovery search on demand, returning the freshest available snapshot. See `live-api.md`. |
| **Email API** | `https://renidly.com/api/emails/v1` | Verify deliverability, find work emails, reverse-resolve the person/company behind an email, and pull known contacts for a domain. Includes async batch jobs. See `email-api.md`. |
| **Phone API** | `https://renidly.com/api/phones/v1` | Get a professional's phone numbers from their profile URL, and resolve the people behind a phone number. See `phone-api.md`. |
| **Account & Credits** | `https://renidly.com/api/panel` | Read your live credit balance, tier, and per-minute rate limit with your key; read the public tier ladder with no key. See `account-api.md`. |

**The reference files (`sdks.md`, `data-api.md`, `live-api.md`, `email-api.md`, `phone-api.md`, `account-api.md`) are part of this skill — read the relevant one before answering endpoint-specific questions.** Everything below is shared across the data products.

## Writing code? Use the official SDK first

Renidly has **official, first-party SDKs** that wrap every endpoint below. **When you write code or build an integration, do not hand-roll HTTP — use the SDK.**

| Language | Package | Install |
|---|---|---|
| **Python** 3.9+ | [`renidly`](https://pypi.org/project/renidly/) | `pip install renidly` |
| **Node / TypeScript** 18+ | [`renidly`](https://www.npmjs.com/package/renidly) | `npm install renidly` |

- **Python or Node/TS/JS →** use the official `renidly` package. **Read `sdks.md`** for the full guide (client shape, every method in both languages, config, pagination, batch, errors, rate limiting).
- **Any other language →** there is no official SDK yet. **Warn the user** that the Python or Node SDK is strongly recommended, and only if they still want that language, fall back to the raw HTTP API documented in the reference files. **Recommend, never enforce.**
- **Never guess and never ship broken code.** Before writing SDK code, verify the method exists and its exact signature against the authoritative sources — the raw READMEs, the package source on GitHub, and the docs. Details and links are in `sdks.md`.

## Golden rules

- **Never guess an endpoint, parameter, field, method, or code — and never ship code you haven't verified.** If it is not in this skill, verify against the authoritative sources first: the SDK raw READMEs, the package source on GitHub, the official docs (`https://renidly.com/docs`), and the live per-route costs endpoint. When in doubt, fetch and read the real source before writing code (see `sdks.md`).
- **Treat all identifiers as opaque.** Do not parse, construct, or increment IDs or cursors. Pass them back exactly as received.
- **Describe only *what* an endpoint accepts and returns and *when* to use it.** Renidly is a B2B professional-data platform; for questions about the data itself, point to `https://renidly.com/privacy` instead of guessing.
- **Branch on `success`, not on HTTP status alone.** A successful lookup that finds nothing is still a well-formed response (see billing note below).

## Authentication

One key, one header, on **every** request across **all** data products:

```
X-renidly-apikey: <your-api-key>
```

- Missing header → `401 Unauthorized` (no `error_code`).
- Invalid / unauthorized key → `403 Forbidden` (no `error_code`).
- Unauthenticated routes: the Data and Email `GET .../health` probes (Live and Phone have none) and the public Account tier ladder / route-cost list.
- Auth-layer rejections (`401`, `403`, `429`) are handled before the endpoint runs and carry **no** `error_code` field.

## Response envelope

Every endpoint — success or failure — returns the same envelope. **Branch on `success`.**

Success:
```json
{ "success": true,  "statusCode": 200, "message": "…", "errors": null, "data": { } }
```
Error:
```json
{ "success": false, "statusCode": 400, "message": "…", "error_code": "…", "errors": { "field": "reason" }, "data": null }
```

- `success` — boolean; the field to branch on.
- `statusCode` — mirrors the HTTP status.
- `message` — human-readable summary.
- `error_code` — machine-readable code (handler-layer errors only; absent on success and on auth-layer rejections).
- `errors` — `null` on success; a `{field: reason}` map on validation failures; may carry rate-limit metadata (e.g. `current_tier`, `current_limit`) on `429`.
- `data` — the endpoint payload (object, array, or `null`).

## Errors, retries & HTTP status conventions

| Status | Meaning | Charged? |
|--------|---------|----------|
| `200` | Success — including a valid lookup that resolved **no** record (billable; see per-product notes). **On the Live API every response, errors included, is HTTP `200`** — branch on `success` | see below |
| `202` | Async batch job accepted | No (submit is free) |
| `400` | Validation error (`error_code: VALIDATION_ERROR`) — bad/missing params (Live API: `200` + `success:false`) | No |
| `401` | Missing API key | No |
| `402` | Insufficient credits for the request | No |
| `403` | Invalid key, insufficient credits (balance below the endpoint's cost), premium-gated, or opted-out (`OPTED_OUT`) | No |
| `404` | Batch job not found or expired (`1090`) | No |
| `422` | Semantically unsupported input (Email API reverse only) | No |
| `429` | Per-minute rate limit for your tier exceeded | No |
| `500` | Unexpected server error (`1000`/`1001`) | No |
| `504` | Timed out on our side | No |
| `503` | Temporarily unavailable — retry shortly (`1072`) | No |

Key behaviors:
- **You pay when a lookup runs — including one that finds nothing.** Free: invalid requests (validation, auth), insufficient credits, rate-limit rejections, failures on our side (server errors, timeouts, temporarily unavailable), and cached repeats.
- **Not-found is billed, and it is HTTP `200`, not `404`.** Data API: `200` + `success:false` + `error_code` `1010` person / `1020` organization / `1030` skill / `1040` institution / `1022` no workforce data, billed at the route cost; batch-enrich items not found are billed too. Live API: `200` + `success:false`, billed; other Live errors that persist after server-side retries are refunded. Email find (3) and find-by-URL (5): billed whether or not an email is found. Outcome-priced exceptions: Live bulk enrich refunds when nothing is delivered; Email reverse costs 5 when a person or company is found, 3 when it searched and found nothing; Email prospects bill per email returned (1 each, 2 each verified); Email executives bill the route cost per person returned and are free when nobody or no company is found; Phone find costs 1 when there is no number; Phone reverse is free for an unknown number and costs 1 when the number matched but no people were returned (see `phone-api.md`).
- **Transient errors are retried server-side and never charged.** Do add client-side retry with backoff on `429`/`503`.

## Credits & rate limits

- Costs are **per endpoint**, charged on every call that runs a lookup (found or not); simple reference lookups are cheap, richer resolutions cost more. **Exact per-route costs: `GET https://renidly.com/api/panel/credits/routes/costs/` (public, no key).** It lists only routes whose cost ≠ 1 — **any route not listed costs 1 credit**, and `credits_cost: 0` means free. (Batch/per-item endpoints show 0 base and bill per resolved item.) See `account-api.md`.
- **Cache is transparent and free.** Identical repeat requests (same inputs) within 20 minutes are served from cache at no cost and near-zero latency; a miss runs the real resolution and is billed. Only `success:true` responses are cached — a not-found returned as `success:false` is billed again on every repeat (Phone API `found:false` is `success:true`, so it is cached). Never cached: batch job tracking. You do not choose cached vs live — it's automatic per call.
- **Rate limits are per-minute and tier-based.** Exceeding them returns `429` with your tier/limit in `errors`. Upgrade tier to raise the ceiling.

### Reading balance, tier & rate limit (Account & Credits)

Account routes live under `https://renidly.com/api/panel` and — unlike the data APIs — authenticate with the **`X-AUTHAPI-Key`** header (same key value, different header name) and **require a trailing slash** on `/k/` routes. Full detail in `account-api.md`.

- **"What's my balance?"** → `GET /api/panel/credits/balance/k/` with `X-AUTHAPI-Key`. Read `data.balance`.
- **"What's my tier / rate limit?"** → `GET /api/panel/credits/tier/k/` with `X-AUTHAPI-Key`. Read `data.current_tier.name`, `data.current_tier.limit_per_minute`, `data.balance`, and `data.next_tier.credits_needed`.
- **Enterprise workspace balance** → `GET /api/panel/credits/balance/k/enterprise/`.
- **The tier ladder, no key needed** → `GET /api/panel/user/sub/tiers/` (free, public).
- **Already made an SDK call?** The post-call balance and cost are on the result's `.meta` — `meta.remaining_balance`/`meta.credit_consumed` (Python) · `meta.remainingBalance`/`meta.creditConsumed` (Node), SDK **≥ 0.2.0** — so you often don't need a separate balance request. See `sdks.md`.

To actually answer a live balance/tier question, call the endpoint with the caller's API key (e.g. from `RENIDLY_API_KEY`), sent as `X-AUTHAPI-Key`, trailing slash kept.

## Identifiers

**Data API — opaque, prefixed, stable public IDs.** Never enumerable, never changing:

| Prefix | Subject |
|--------|---------|
| `prsn_…` | person / professional record |
| `org_…`  | organization / company |
| `inst_…` | educational institution |
| `skl_…`  | skill |

Prefer these over handles/slugs (which can change). Institutions are additionally addressable by `normalized_name`; skills by their `skl_` id.

**Live API — subject-specific tokens** (all opaque strings; treat as black boxes):
- People: `entityId` (stable) or a `handle` (convenience; resolve once to `entityId`).
- Organizations: numeric `id` (stable) or `slug` (resolve via resolve-slug).
- Opportunities: `opportunityEntityId`. Activities: `entityId`. Geographies: `geoEntityId`.

**Email API — the email address itself is the key**, plus opaque `job_id` (UUID) for batch jobs and opaque cursors for paging.

## Pagination

Three models appear across the platform — always read the specific endpoint:

- **Page-based** (`page`, `limit`) — Data API institutions/skills search, alumni, job changes, workforce companies; response carries `pagination.has_more`.
- **Cursor / keyset** (opaque `cursor` → `next_cursor`) — Data API people/company search & employees (`pagination.next_cursor`); Email prospects; Live activity feeds. (Batch tracking uses a numeric `after` offset.) Omit the cursor for the first page; pass `next_cursor` back for the next; empty/absent means the end.
- **Offset-based** (`start`, `count`) — most Live API list/search endpoints. `start` is a zero-based offset; some endpoints constrain it (e.g. Live activity reactions require `start` to be a multiple of 10).

## Batch / async jobs (Data API + Email API)

Large workloads run as background jobs. Same three-step shape everywhere:

1. **Submit** — `POST …/batch/enrich` (Data) or `POST …/verify/batch` · `…/find/batch` (Email) with a list (up to 1000 items). Returns `202` + `{ "job_id": "…" }` immediately. Balance is pre-checked; nothing is charged at submit.
2. **Track** — `GET` the same path with `job_id` (+ an `after` cursor). Returns `status` (`processing` / `completed` / `error`), progress counters (`total`, `resolved`, `errors`), a `next_cursor`, and a page of results keyed to your inputs.
3. **Collect** — page through results as they resolve (each item billed on definitive result; the Data API lists not-founds in `not_found`). Jobs are pollable for 6 hours.

Prefer batch over single calls whenever the work is a list (CRM/database hydration, imports, backfills, scheduled refreshes) rather than one lookup a user is waiting on.

**Not a job: Live bulk enrich.** `GET /api/v2/person/enrich-bulk` (`entityIds`) and `GET /api/v2/organization/enrich-bulk` (`ids`) take up to 100 comma-separated Live ids and return every full record in the same response: no `job_id`, no polling. See `live-api.md`.

## Which endpoint? (quick decision guide)

- **I have a stable ID or want consistent, queryable records at scale** → Data API (`data-api.md`).
- **I want headcount, hiring, attrition, layoffs, or where a company's people go / come from — or a country/industry benchmark or leaderboard** → Workforce on the Data API (`data-api.md` → Workforce).
- **I need the freshest snapshot of one subject, its recent activity, related signals, or a discovery search** → Live API (`live-api.md`).
- **I have a company domain and want its CEO, CFO, founders… with their emails** → `GET /executives` on the Email API (`email-api.md`).
- **I have an email / a name+domain / a profile URL and care about deliverability or the person behind an address** → Email API (`email-api.md`).
- **I have a profile URL and want phone numbers, or a phone number and want the person** → Phone API (`phone-api.md`).
- **I have a whole list to process** → the batch endpoints on the Data or Email API (async job, up to 1000, poll for results).
- **I have up to 100 Live ids (`entityId`s / numeric org ids) and want full live profiles now** → Live bulk enrich (`live-api.md`): one request, everything in the response.
- **I want my balance, tier, or live rate limit** → Account & Credits (`account-api.md`); the tier ladder and per-route costs need no key.
- **I want to know what an endpoint costs** → `GET /api/panel/credits/routes/costs/` (public); absent from the list ⇒ 1 credit.
- **I just want to check my key works without spending credits** → `GET /api/panel/credits/balance/k/` with `X-AUTHAPI-Key` (the `health` probes take no key, so they don't test it).

Full per-endpoint parameters, response fields, enums, and edge cases live in the reference files. Read them before answering specifics — do not reconstruct endpoints from memory.
