# ZARZOOM API endpoint reference

Quick lookup of every endpoint this Skill calls. For the canonical
spec see `https://zarzoom.com/api/v1/openapi.json`.

All endpoints require:
- `Authorization: Bearer ${ZARZOOM_API_KEY}`
- HTTPS to `https://zarzoom.com/api/v1`

Content submits (`POST /content/articles`, `/content/shorts`,
`/content/videos` and `POST /posts`) additionally require:
- `Idempotency-Key: <UUID v4>` (a fresh one per logical request)

Requests with a body use `Content-Type: application/json` (unless noted
otherwise).

Rate limits: every endpoint allows 60 requests per minute per key,
counted separately for each method and path, with a ceiling of 6,000
requests per hour per workspace across all keys. Daily caps per
workspace (successful requests only, reset at midnight UTC, the same on
every plan): 40 content submits, 120 presigns, 200 calendar edits and
cancels combined.

## Uploads

### POST /uploads/presign

Mint a presigned R2 PUT URL for an image or video upload. Scope:
`api:write:content`. No `Idempotency-Key` needed.

| Body field | Type | Required | Notes |
|---|---|---|---|
| content_type | `"image" \| "video"` | yes | |
| mime_type | string | yes | image/jpeg, image/png, image/webp (max 5 MB); video/mp4, video/quicktime (max 100 MB) |
| file_size_bytes | integer | yes | Used for content-length enforcement on the PUT |

Response 200 (standard envelope — fields under `data`):
```json
{
  "data": {
    "upload_url": "https://<r2-presigned-url>",
    "upload_key": "uploads/<workspace_id>/<uuid>.<ext>",
    "expires_at": "2026-05-25T11:30:00Z"
  },
  "meta": { "api_version": "1.0", "request_id": "..." }
}
```

The presigned URL is valid for **15 minutes**. PUT bytes directly to
`data.upload_url` with the matching `Content-Type` header; ZARZOOM
HEAD-checks the key when the parent submission is created.

## Submissions (writes)

All three need scope `api:write:content` and an `Idempotency-Key`.

### POST /content/articles

| Body field | Type | Required | Notes |
|---|---|---|---|
| title | string | yes | ≤ 200 chars |
| body | string | yes | HTML; ≤ 12,000 chars after strip, ≤ 2,000 words |
| image_keys | string[] | no | R2 keys from /uploads/presign; ≤ 10 |
| image_alts | string[] | no | Length must match image_keys; each ≤ 200 chars |
| hero_image_key | string | no | Promoted as the hero image; may duplicate image_keys[0] |
| hashtags | string[] | no | ≤ 10; each ≤ 64 chars |
| selected_platforms | string[] | no | Platform ids from /capabilities/platforms (e.g. `x`, `google_business`); ≤ 20; omit for every connected platform |

Response 202 (standard envelope — submission under `data`):
```json
{
  "data": {
    "submission_id": "uuid",
    "status": "pending",
    "message": "Submitted. Our automatic check is next: follow it at status_url.",
    "status_url": "https://zarzoom.com/api/v1/submissions/<id>",
    "per_platform_status": [
      { "platform": "facebook", "eligible": true },
      { "platform": "x", "eligible": false, "reason": "content_type_unsupported", "message": "Not posted to X: X doesn't support articles." }
    ],
    "scheduled": { "mode": "now", "planned_date": null, "planned_time": null, "note": "..." }
  },
  "meta": { "api_version": "1.0", "request_id": "..." }
}
```

`status` is `pending` on a new submission. The automatic check reads it
next, usually within a minute: poll `status_url` for the result.

`per_platform_status` lists the connected platforms, or the ones named
in `selected_platforms`. An empty array means no connected account. If
none of the named platforms can take the post, nothing is created:
`422 nothing_to_post`. `reason` is one of `platform_not_connected`,
`content_type_unsupported`, `content_too_long`, `video_too_long`,
`too_many_images`, `image_required`. Any other keys on the entries are
always null.

### POST /content/shorts

| Body field | Type | Required | Notes |
|---|---|---|---|
| text | string | yes | Text-only: 50–150 words. With image_key: any non-empty caption ≤ 150 words. Max 1,200 chars |
| image_key | string | no | Single R2 key |
| hashtags | string[] | no | ≤ 10; each ≤ 64 chars |
| selected_platforms | string[] | no | |

### POST /content/videos

| Body field | Type | Required | Notes |
|---|---|---|---|
| video_key | string | yes | R2 key from /uploads/presign (content_type: video) |
| caption | string | yes | ≤ 500 chars |
| duration_seconds | number | no | ≤ 60. Used to skip platforms with shorter limits; if omitted, those checks don't run |
| file_bytes | integer | no | ≤ 100 MB |
| hashtags | string[] | no | ≤ 10; each ≤ 64 chars |
| selected_platforms | string[] | no | |

## Status reads

### GET /submissions

Scope: `api:read:status`. Query params: `status`
(`pending|approved|rejected|archived|all`, default `all`),
`content_type` (`article|short|video|all`), `since` (ISO 8601),
`limit` (1–50, default 20), `cursor`.

Standard list envelope: `data` is the array, newest first;
`meta.next_cursor` is the pagination cursor (null on the last page).
Each `data[]` item includes `submission_id`, `content_type`, `status`,
`preview`, `rejection_reason_category`, `rejection_notes`,
`reviewed_at`, `created_at`, `updated_at`.

### GET /submissions/{id}

Scope: `api:read:status`. Returns the full submission under `data`:
`status`, `content_type`, `payload`, `hold` (`{ reason, message,
can_publish_anyway, url }` or null), `rejection` (`{ category, notes }`
or null), `per_platform_status`, `reviewed_at`, `created_at`,
`audit_trail` and a few ids. `per_platform_status` is the eligibility
verdict only; it never shows posting results. For those, use
`GET /posts/queue`. A `pending` submission with a `hold` waits for the
workspace owner, who decides at `hold.url`. An `archived` submission
was cancelled or deleted. See SKILL.md "Tool: check submission status".

### GET /posts/{post_id}/status

Scope: `api:read:status`. `post_id` is a post `id` from the content
lists (`GET /content/*`). The roll-up `status` (`posted | pending |
failed | partial`) + `platforms[]` array are under `data`. Each platform
entry has `platform`, `status` (`posted | pending | retrying | failed`),
`posted_at`, `post_url`, `error_code`, `next_attempt_at`,
`retry_reason`.

## Content reads

Scope: `api:read:content`.

### GET /content/articles | /content/shorts | /content/videos

Query params: `limit` (1–50, default 20), `cursor`, `since` (ISO 8601
timestamp; only posts updated after it).

Standard list envelope: `data` is the array of posts,
`meta.next_cursor` is the pagination cursor (null on the last page).
Posts are approved and published, **oldest first by update time**; pass
`since` to get recent ones. Items are summaries only: `id`, `slug`,
`title`, `language`, `published_at`, `updated_at`, `post_type`,
`hero_image_id`, `seo_title`, `seo_description`.

### GET /content/articles/{id} | /content/shorts/{id} | /content/videos/{id}

Per-item detail — the post object is under `data`.

## Posts (unified)

### POST /posts

Unified create over the typed compliance chain. Scope: `api:write:content`.
Requires `Idempotency-Key`. Posting is async (automatic check → posting;
the owner approves first in a review-first workspace).

| Body field | Type | Notes |
|---|---|---|
| type | `"article" \| "short" \| "video"` | required; selects the content fields |
| ...content | — | the type's fields (see Submissions above) |
| selected_platforms | string[] | optional |
| schedule | object | optional; `{ mode: "now" \| "at", time?: "HH:MM" }` (default `now`). `time` is in the workspace timezone (UTC if none is set) |

202 `data`: `{ submission_id, status, message, status_url,
per_platform_status[], scheduled: { mode, planned_date, planned_time, note } }`.
`status` is `pending`, as for the typed endpoints.
`scheduled` states when posting will begin. Inactive subscription → 402;
reused key + different body → 422.

### POST /posts/validate

READ-ONLY. Same body as create; runs content + eligibility checks and returns
`{ valid, errors[], per_platform_status[] }` with HTTP 200, even when
`valid` is false. Inserts nothing. Scope: `api:read:content`.

### GET /posts/queue

READ-ONLY poster queue (allowlist projection — no engine internals, no raw
media keys). Scope: `api:read:status`. Query: `limit` (1..100, default 50),
`cursor`. Newest first by update time. Each item: `{ post_id, platform,
status, posted_at, post_url, error_code, next_attempt_at, retry_reason,
updated_at }`, status ∈ `pending | posting | posted | retrying | failed`.
`retrying` means a temporary failure that ZARZOOM retries by itself at
`next_attempt_at`. `error_code` is sanitised (e.g. `delivery_failed`) —
never a raw provider error. Use this for posting results and post URLs.

### POST /posts/queue/{id}/cancel

Cancel the still-queued platform rows of a post (`id` = the queue's `post_id`).
Scope: `api:write:content`. Race-free (cancels only rows not yet claimed by the
poster). PARTIAL: returns `{ post_id, cancelled_count, platforms: [{ platform,
outcome }] }` where outcome ∈ `cancelled | already_posting | already_posted |
failed`. Never implies a whole-post cancel. 404 if the post has no queue.

### POST /submissions/{id}/cancel

Withdraw a submission that has not passed the check yet.
Scope: `api:write:content`. Returns `{ submission_id, cancelled, status,
message }` with `status: "archived"`. 409 `not_cancellable` if it is already
approved, rejected or archived (`error.details.current_status`), or if that
is `pending`, still being prepared: try again in two minutes. 404 if not
found.

## Calendar (read + override)

`PUT /calendar/{id}` is a naturally-idempotent update — it does NOT
require an `Idempotency-Key` (unlike the content submits above).

### GET /calendar

List the workspace content calendar (tightened external projection).
Scope: `api:read:content`.

| Query | Type | Default | Notes |
|---|---|---|---|
| from | date (YYYY-MM-DD) | today | inclusive lower bound on planned_date |
| to | date (YYYY-MM-DD) | today + 14d | inclusive upper bound |
| limit | integer | 50 | 1..100 |
| cursor | string | — | opaque; `meta.next_cursor` is null on the last page |

`data` is the array of calendar items; each EXCLUDES every internal field
(tenant id, costs, pipeline columns, director notes) and surfaces video as
a 15-minute presigned `video_url` — never the raw R2 key.

### PUT /calendar/{id}

Override one calendar entry. Scope: `api:write:content`.

| Body field | Type | Notes |
|---|---|---|
| worker_instructions | object | only headline (≤200) / hook (≤300) / angle (≤1000) / cta (≤200) / tone (≤100) / hashtags (≤30×≤100) / key_points (≤20×≤500) |
| user_notes | string \| null | ≤ 2000 |
| platforms_override | object \| null | `{ enabled?: string[], disabled?: string[] }` |
| override_reason | string \| null | ≤ 500 |

Unknown keys (including `status`) → 400. `status` is route-derived, never
agent-set: editing an item that hasn't posted yet sets it to
`user_override`. Posted / posting rows → 403. Every edit forces
`is_user_edited = true`. Response `data` is the updated item.

## Analytics

Scope: `api:read:analytics`. All three take `window=7d|30d|90d|all`
(default `30d`; any other value → 400). There is no `days` parameter.
Each response uses the standard envelope — the stats object is under
`data`. These are the only figures available; don't invent others.

### GET /me/stats/overview

`data`: `window`, `since`, `data_completeness` (`complete | partial |
empty`), `earliest_analytics_at`, and `totals`: `total_content_created`,
`total_posts_published` (one per platform a post went to),
`total_reach` (views), `total_engagement` (likes + comments + shares +
saves).

### GET /me/stats/top

Query: `window`, `limit` (1–10, default 5).

`data`: `window`, `limit`, `data_completeness`, `top_articles[]` and
`top_videos[]`, each ranked by reach. Each item: `post_id`, `title`,
`slug`, `reach`, `engagement` (plus the calendar id). Shorts are not
included.

### GET /me/stats/by-platform

Query: `window`.

`data`: `window`, `data_completeness`, `platforms[]` sorted by reach.
Each entry: `platform`, `posts_published`, `reach`, `engagement`,
`followers_latest` (latest follower count, or null).

## Discovery

### GET /capabilities/platforms

Scope: `api:read:status`. No query params. Standard envelope — `data`
holds the discovery object, whose `data.platforms` is an array of all
11 supported platforms, each with:

- `id`, `name`
- `connected: boolean` (for THIS workspace)
- `supports: { article: bool, short: bool, video: bool }`
- `limits: { max_text_chars, max_video_seconds, max_image_size_mb, max_video_size_mb, images_per_post }`
- `requires_image: boolean` (true for Instagram and Pinterest — posts without an image are skipped there; videos are not affected)
- `structural_notes: string[]` (free-text guidance)

Platform ids: `facebook`, `instagram`, `tiktok`, `youtube`, `x`,
`linkedin`, `threads`, `pinterest`, `reddit`, `bluesky`,
`google_business`.

### GET /usage

Scope: `api:read:status`. Query: `from` / `to` (ISO 8601; default the
last 30 days). `data`: `key` (`scopes`, `expires_at`, `ip_allowlist`),
`window`, `usage` (`total_requests`, `by_endpoint`, `by_day`,
`by_status`), `rate_limit` (`read_per_minute` and the content-submit
window: `write_per_day`, `write_used_today`, `write_remaining_today`,
`write_resets_at`).

## Reference

- OpenAPI 3.1 spec: `https://zarzoom.com/api/v1/openapi.json`
- Customer dashboard: `https://zarzoom.com/dashboard/api-keys`
- Docs page: `https://zarzoom.com/dashboard/api-keys/docs`
