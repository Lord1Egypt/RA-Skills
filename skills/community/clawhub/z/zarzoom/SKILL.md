---
name: zarzoom
description: Submit articles, shorts, and videos to ZARZOOM for multi-platform social posting. Check submission status, pull analytics, see which platforms each post will land on. Uses customer-managed zarz_live_* API keys.
version: 1.2.0
homepage: https://zarzoom.com/dashboard/api-keys
metadata:
  {
    "openclaw":
      {
        "emoji": "🚀",
        "homepage": "https://zarzoom.com/dashboard/api-keys",
        "requires": { "env": ["ZARZOOM_API_KEY"] },
        "primaryEnv": "ZARZOOM_API_KEY",
        "envVars": [ { "name": "ZARZOOM_API_KEY", "required": true, "description": "Your ZARZOOM developer API key. Create one at https://zarzoom.com/dashboard/api-keys." } ]
      }
  }
---

# ZARZOOM Skill for OpenClaw

This skill lets the user submit content to ZARZOOM — a multi-platform
social-posting service with built-in compliance moderation — through
natural-language prompts.

ZARZOOM publishes the user's content across their connected social
accounts (Facebook, LinkedIn, X, Instagram, TikTok, YouTube, Threads,
Bluesky, Pinterest, Reddit, Google Business).

Every submission is checked before it posts. Tell the user how this
works on their first submission:

- A new submission comes back `pending`. An automatic safety check then
  reads it, usually within a minute, and its status becomes `approved`.
  Nobody at ZARZOOM has to approve it.
- If the check is unsure, the post is held and the workspace owner
  decides, not ZARZOOM. Its status stays `pending` and `hold` says why
  and where to decide.
- If the check finds something seriously harmful, the status becomes
  `rejected`. It can't be posted: change it and send a new one.
- If the workspace is set to review posts first, the owner approves the
  post in the ZARZOOM dashboard
  (`https://zarzoom.com/dashboard/approval`) before it is checked and
  posted.

## Core conventions

- **Base URL:** `https://zarzoom.com/api/v1`
- **Auth header on every call:** `Authorization: Bearer ${ZARZOOM_API_KEY}`
- **Content submits require:** `Idempotency-Key: <fresh UUID v4>` on
  `POST /content/articles`, `/content/shorts`, `/content/videos` and
  `POST /posts`. Other endpoints don't need it.
- **Content-Type for JSON bodies:** `application/json`
- **Content-Type for presigned R2 PUTs:** the file's mime type (e.g. `image/jpeg`)

**Rate limits:**
- Every endpoint allows **60 requests per minute per key**, counted
  separately for each method and path.
- Content submits are capped at **40 successful submits per workspace
  per day**. The day resets at midnight UTC.
- Upload URLs (`/uploads/presign`) have their own cap of 120 per day.
  Calendar edits and cancels share a cap of 200 per day.
- Failed requests don't count toward the daily caps. The daily caps
  are the same on every plan.

If a call returns 429, tell the user when they can retry. Every 429
sends `Retry-After` (seconds). The daily caps also send
`X-RateLimit-Reset` as an ISO timestamp, plus `error.details.reset_at`.

## Configuration

The user pastes their ZARZOOM API key into `~/.openclaw/openclaw.json`:

```json5
{
  skills: {
    entries: {
      "zarzoom": {
        enabled: true,
        apiKey: {
          source: "env",
          provider: "default",
          id: "ZARZOOM_API_KEY"
        },
        env: {
          ZARZOOM_API_KEY: "zarz_live_..."
        }
      }
    }
  }
}
```

If `ZARZOOM_API_KEY` is unset, refuse to call the API and tell the
user where to get a key: `https://zarzoom.com/dashboard/api-keys`.

New keys are read-only by default. Submitting, editing and cancelling
need a key with the `api:write:content` scope ("Submit new content"),
which the user ticks when creating the key.

---

## Tool: submit an article

**When to use:** the user asks to post, publish, schedule, or share a
longer-form piece of text — typically with a title, body, optional
images, and a choice of which platforms to post to. The body should
arrive as HTML (wrap plain paragraphs in `<p>...</p>` if the user
provides plain text).

**Conversational flow:**

1. Confirm the title, body, hashtags (if any), and target platforms
   with the user. If they haven't specified platforms, ask which ones
   they want — or default to all their connected platforms (call the
   `discover platforms` tool first to find out).

2. **If the user attached one or more images:** for each image, do
   the two-step presigned R2 upload:

   ```
   # Step 1 — get an upload URL
   POST https://zarzoom.com/api/v1/uploads/presign
   Authorization: Bearer ${ZARZOOM_API_KEY}
   Content-Type: application/json

   { "content_type": "image",
     "mime_type": "image/jpeg",        # or image/png, image/webp
     "file_size_bytes": <bytes> }
   ```

   Response is `{ "data": { "upload_url": "...", "upload_key": "uploads/...", "expires_at": "..." }, "meta": { ... } }`. Read `data.upload_key` (and PUT to `data.upload_url`).

   ```
   # Step 2 — PUT the bytes directly to R2
   PUT <upload_url>
   Content-Type: image/jpeg            # match the mime_type from step 1

   <raw bytes>
   ```

   Collect every returned `data.upload_key` into an array. Do NOT pass
   `data.upload_url` or `data.expires_at` to the submit call — only the key.

3. Submit the article:

   ```
   POST https://zarzoom.com/api/v1/content/articles
   Authorization: Bearer ${ZARZOOM_API_KEY}
   Content-Type: application/json
   Idempotency-Key: <fresh UUID>

   {
     "title": "...",
     "body": "<p>...</p><p>...</p>",
     "image_keys": ["uploads/<ws>/<uuid>.jpg", ...],   # optional
     "image_alts": ["...", ...],                       # optional, must match image_keys.length when present
     "hashtags": ["socialmedia", "marketing"],         # optional, max 10
     "selected_platforms": ["facebook", "linkedin"]    # optional
   }
   ```

4. The response is a 202 Accepted. The body is the standard envelope —
   the submission object lives under `data`, framework metadata under
   `meta`:

   ```json
   {
     "data": {
       "submission_id": "...",
       "status": "pending",
       "message": "Submitted. Our automatic check is next: follow it at status_url.",
       "status_url": "https://zarzoom.com/api/v1/submissions/...",
       "per_platform_status": [
         { "platform": "facebook", "eligible": true },
         { "platform": "linkedin", "eligible": true },
         { "platform": "x",        "eligible": false, "reason": "content_type_unsupported", "message": "Not posted to X: X doesn't support articles." }
       ],
       "scheduled": { "mode": "now", "planned_date": null, "planned_time": null, "note": "..." }
     },
     "meta": { "api_version": "1.0", "request_id": "..." }
   }
   ```

   `data.status` is `pending` on a new submission: the automatic check
   comes next. Call **check submission status** about a minute later to
   see the result. Any other keys on the
   `per_platform_status` entries are always null; ignore them.

5. **Tell the user** (read everything off `data`):
   - The status:
     - `pending` — it is being checked automatically, which usually
       takes under a minute. This is normal. If it stays `pending`,
       check its status and read `hold`.
     - `approved` — it passed and will post at the next available slot.
   - The platforms it WILL post to (the `data.per_platform_status`
     entries with `eligible: true`).
   - The platforms it WILL skip (the `data.per_platform_status`
     entries with `eligible: false`), with the `message` for each.
   - A platform the user named that isn't connected is listed with
     `reason: "platform_not_connected"`. If none of the named platforms
     can take the post, nothing is created and the answer is
     `422 nothing_to_post`.
   - If `data.per_platform_status` is empty, the workspace has no
     connected account (or ZARZOOM could not read them just then). Tell
     the user to connect their social accounts at
     `https://zarzoom.com/dashboard/connect-accounts`.
   - Where to track it: `https://zarzoom.com/my-content`

**Body conventions:**
- HTML, not Markdown. If the user gives Markdown or plain text, wrap
  each paragraph in `<p>...</p>` and convert `**bold**` to `<strong>`
  + `*italic*` to `<em>` + bullet lists to `<ul><li>...</li></ul>`.
- Max body length is **12,000 characters** after HTML strip; max
  **2,000 words**. The endpoint will reject longer bodies.
- Inline `<img>` tags in the body are OK but won't be posted to social
  platforms as images — for that, use `image_keys`.

**Per-image conventions:**
- Allowed mime types: `image/jpeg`, `image/png`, `image/webp`.
- Max **5 MB** per image.
- Max **10 images** per article.
- `image_alts[]` (if provided) must have the same length as `image_keys[]`;
  each alt is at most 200 characters.
- Instagram skips articles that have no image. (Pinterest doesn't take
  articles at all.)

---

## Tool: submit a short

**When to use:** the user asks to post a quick text-only or
text-plus-one-image piece. Text-only shorts are constrained to
50–150 words; with an image attached the text is a CAPTION — any
non-empty text up to 150 words is accepted.

**Conversational flow:**

1. Confirm the text and target platforms. If the user attached an
   image, do the presigned upload as in step 2 of the article tool —
   shorts take at most one image.

2. Submit:

   ```
   POST https://zarzoom.com/api/v1/content/shorts
   Authorization: Bearer ${ZARZOOM_API_KEY}
   Content-Type: application/json
   Idempotency-Key: <fresh UUID>

   {
     "text": "...",
     "image_key": "uploads/<ws>/<uuid>.jpg",           # optional, single image only
     "hashtags": ["..."],                              # optional, max 10
     "selected_platforms": ["x", "bluesky", "threads"] # optional
   }
   ```

3. Response is the same 202 envelope as articles — read the submission
   fields off `data` (`data.submission_id`, `data.status`,
   `data.per_platform_status`). Tell the user the same things as for
   an article (the status, where it will and won't
   post, connect accounts if the list is empty).

**Constraints:**
- **Text-only: 50–150 words.** With `image_key`: any non-empty text
  up to 150 words (a one-line caption is fine). Max 1,200 characters
  either way.
- Single image only (use `image_key`, not `image_keys[]`).
- Same image mime / size rules as articles.
- A text-only short is skipped on Instagram and Pinterest (both need
  an image). Platforms with short text limits (X 280, Bluesky 300
  characters) skip text that is too long.

---

## Tool: submit a video

**When to use:** the user asks to post a video clip with a caption.
Often "post my reel" or "share this video."

**Conversational flow:**

1. Confirm the caption and target platforms.

2. Presigned upload for the video (mime `video/mp4` or
   `video/quicktime` (.mov), max 100 MB):

   ```
   POST https://zarzoom.com/api/v1/uploads/presign
   { "content_type": "video", "mime_type": "video/mp4", "file_size_bytes": <bytes> }
   ```

   PUT the bytes. Collect the resulting `data.upload_key` → that's `video_key`.

3. Submit:

   ```
   POST https://zarzoom.com/api/v1/content/videos
   Authorization: Bearer ${ZARZOOM_API_KEY}
   Content-Type: application/json
   Idempotency-Key: <fresh UUID>

   {
     "video_key": "uploads/<ws>/<uuid>.mp4",
     "caption": "...",
     "duration_seconds": 42,                             # optional, ≤ 60
     "hashtags": ["..."],                                # optional, max 10
     "selected_platforms": ["instagram", "tiktok"]       # optional
   }
   ```

4. Same 202 envelope — read the submission fields off `data`
   (`data.submission_id`, `data.status`, `data.per_platform_status`).
   Tell the user the same things as for an article. Videos go through
   the same automatic check; what is said in them is checked too.

**Constraints:**
- Video duration must be ≤ **60 seconds**. The API uses
  `duration_seconds` to skip platforms with shorter limits (e.g.
  Google Business allows 30 s). If you leave it out, those checks
  don't run. Probe the duration before submitting if you can; if the
  user attached a >60s video, tell them ZARZOOM v1 only supports
  short clips.
- Max **100 MB** video file.
- Caption max **500 chars**. Hashtags go in `hashtags`, not the caption.

---

## Tool: check submission status

**When to use:** the user asks "did my last submission post?" or
"what's the status of submission X?" or about a minute after sending
something, to see whether it passed the check.

**Call:**

```
GET https://zarzoom.com/api/v1/submissions/<submission_id>
Authorization: Bearer ${ZARZOOM_API_KEY}
```

**Response shape** (standard envelope — the submission is under `data`):

```json
{
  "data": {
    "submission_id": "...",
    "status": "pending" | "approved" | "rejected" | "archived",
    "content_type": "article" | "short" | "video",
    "created_at": "...",
    "reviewed_at": "..." | null,
    "hold": { "reason": "...", "message": "...", "can_publish_anyway": true, "url": "..." } | null,
    "rejection": { "category": "...", "notes": "..." } | null,
    "per_platform_status": [
      { "platform": "facebook", "eligible": true },
      { "platform": "linkedin", "eligible": true },
      { "platform": "x",        "eligible": false, "reason": "content_too_long", "message": "..." }
    ]
  },
  "meta": { "api_version": "1.0", "request_id": "..." }
}
```

`data` also carries the submitted `payload` and an `audit_trail`.
`per_platform_status` is the eligibility verdict only: where the post
will and won't go. It does not say whether a platform has posted yet.
For posting progress and post URLs, use **check the posting queue**
below.

**How to translate to the user** (read everything off `data`):
- **`data.status` = 'pending' and `data.hold` is null:** "It's still
  being checked. This usually takes under a minute."
- **`data.status` = 'pending' with a `data.hold`:** it is waiting for
  the workspace owner, not for ZARZOOM. Give them `data.hold.message`
  and the link in `data.hold.url`, where they can decide.
- **`data.status` = 'approved':** "It passed the check. It will post to
  <list eligible platforms>." Then check the posting queue for progress
  and post URLs.
- **`data.status` = 'rejected':** "This one won't be posted.
  `<data.rejection.notes>`" If the category is `not_posted`, the fault
  was ZARZOOM's: offer to send it again. Otherwise the user can change it
  and send a new one.
- **`data.status` = 'archived':** "This submission was cancelled or
  deleted. It will not post."

---

## Tool: list my submissions

**When to use:** "show me my pending submissions" / "what's in my
queue?" / "show me what got rejected this week."

**Call:**

```
GET https://zarzoom.com/api/v1/submissions?status=pending
Authorization: Bearer ${ZARZOOM_API_KEY}
```

Optional query parameters:
- `status=pending|approved|rejected|archived|all` (default `all`)
- `content_type=article|short|video|all` (default `all`)
- `since=<ISO 8601>` (only submissions that changed after this time)
- `limit=20` (1–50; default 20)
- `cursor=<opaque>` (for pagination; the next page's cursor is at
  `meta.next_cursor`)

The response is the standard list envelope: `data` is the array of
submissions, newest first, and `meta.next_cursor` is the pagination
cursor (null on the last page). Each item has `submission_id`,
`content_type`, `status`, `preview`, `rejection_reason_category`,
`rejection_notes`, `reviewed_at`, `created_at` and `updated_at`.
Render `data` as a short list — date, content type, status, brief
preview. Don't dump the full JSON.

---

## Tool: check my usage

**When to use:** "how many API calls have I made?" / "what can this key
do?" / "how much of my daily write quota is left?" / "when does my key
expire?"

**Call:**

```
GET https://zarzoom.com/api/v1/usage
Authorization: Bearer ${ZARZOOM_API_KEY}
```

Optional query parameters:
- `from` / `to` (ISO 8601) — usage window. Defaults to the last 30 days.

Requires scope `api:read:status` (granted to every key by default).
`data` contains:
- `key` — this key's `scopes`, `expires_at` (null = never), and
  `ip_allowlist` (empty = any IP).
- `usage` — `total_requests` plus `by_endpoint`, `by_day`, `by_status`
  (all counts; workspace-scoped).
- `rate_limit` — `read_per_minute` (60) and the content-submit window
  (`write_per_day`, `write_used_today`, `write_remaining_today`,
  `write_resets_at`).

Use it to answer "what's left today" before a batch of submits, or to
confirm a key's scopes/expiry. Summarise — don't dump the raw arrays.

---

## Tool: list my content

**When to use:** "show me my recent articles" / "what shorts have I
posted?" / "give me my last 10 videos."

**Calls (one per content type):**

```
GET https://zarzoom.com/api/v1/content/articles?limit=20
GET https://zarzoom.com/api/v1/content/shorts?limit=20
GET https://zarzoom.com/api/v1/content/videos?limit=20
Authorization: Bearer ${ZARZOOM_API_KEY}
```

Optional query parameters:
- `limit` (1–50, default 20)
- `cursor` (opaque pagination cursor)
- `since` (ISO 8601 timestamp — only posts updated after this time)

Each response is the standard list envelope: `data` is the array of
posts and `meta.next_cursor` is the pagination cursor (null on the last
page). The lists hold approved, published posts, **oldest first by
update time**. To see recent posts, pass `since` (e.g. 7 days ago) and
follow `meta.next_cursor` to the last page.

List items are summaries only: `id`, `slug`, `title`, `language`,
`published_at`, `updated_at`, `post_type`, `hero_image_id`,
`seo_title`, `seo_description`. Show the user a condensed list (title,
date).

For details on one item, call the per-id endpoint (the post object is
under `data`):
- `GET /api/v1/content/articles/<id>`
- `GET /api/v1/content/shorts/<id>`
- `GET /api/v1/content/videos/<id>`

---

## Tool: create a post

**When to use:** "post this article" / "schedule a short for 2pm" / "publish
my video."

**Posting is NOT instant.** Every post is checked automatically first (see the
top of this file), usually within a minute. A post the check is unsure about
waits for the workspace owner, and so does every post in a review-first
workspace. Posting then
starts at the scheduled slot. Tell the user that plainly — never imply it went
out immediately.

**Call:**

```
POST https://zarzoom.com/api/v1/posts
Authorization: Bearer ${ZARZOOM_API_KEY}
Idempotency-Key: <fresh UUID>
Content-Type: application/json

{
  "type": "article",                          // or "short" | "video"
  "title": "...", "body": "<p>...</p>",        // the type's fields (see submit tools)
  "selected_platforms": ["linkedin", "x"],     // optional
  "schedule": { "mode": "at", "time": "14:00" } // optional; default { "mode": "now" }
}
```

Upload media first via `/uploads/presign` and reference the keys
(`image_keys` / `image_key` / `video_key`), exactly like the per-type submit
tools. Scheduling is honest: `mode: "now"` = the earliest slot after approval;
`mode: "at"` with `time: "HH:MM"` (24h, the workspace timezone, or UTC if
none is set) pins the time, rolling to the next day if it has already
passed. A workspace with a preferred posting time posts at that time instead,
so there `mode: "at"` is refused with `409 schedule_conflict`: send `"now"`,
or ask the owner to clear the preferred time in ZARZOOM. The 202 response is the same as the per-type submit tools — handle
`data.status` the same way — and also carries
`data.scheduled` (the resolved date/time + a note) and
`data.submission_id` / `data.status_url` for polling. Requires
`api:write:content`.

---

## Tool: validate a post (dry run)

**When to use:** before posting, to check what will pass — "will this run on
all my platforms?"

Same body as **create**, but POST to `/api/v1/posts/validate`. It runs the
content + per-platform eligibility checks and returns
`{ valid, errors[], per_platform_status[] }` with HTTP 200, even when
`valid` is false. It writes NOTHING. Requires `api:read:content`.

---

## Tool: check the posting queue

**When to use:** "what's posting?" / "did my posts go out?"

```
GET https://zarzoom.com/api/v1/posts/queue?limit=50
Authorization: Bearer ${ZARZOOM_API_KEY}
```

`data` is the per-platform queue, newest first by update time; each item is
`{ post_id, platform, status, posted_at, post_url, error_code, next_attempt_at,
retry_reason, updated_at }` where status is
`pending | posting | posted | retrying | failed`. `retrying` means a send
failed with a temporary error and ZARZOOM will try again by itself at
`next_attempt_at`. `error_code` is a safe code (e.g. `delivery_failed`), never
a raw provider error. `limit` is 1–100 (default 50); `meta.next_cursor`
paginates. Use this for posting results and post URLs. A submission's
response does not include the queue's `post_id`, so match queue rows by
platform and time. Requires `api:read:status`.

---

## Tool: cancel a post

**When to use:** "cancel that post" / "stop the Friday article" / "withdraw my
submission."

Pick by where the post is:

1. **Before it passes the check** (status still `pending`) — cancel the submission:
   ```
   POST https://zarzoom.com/api/v1/submissions/<submission_id>/cancel
   Authorization: Bearer ${ZARZOOM_API_KEY}
   ```
   Withdraws it so it is never posted; its status becomes `archived`.
   409 `not_cancellable` if it is already approved, rejected or archived.
   If `details.current_status` is still `pending`, it is being prepared:
   try again in two minutes. Most submissions pass quickly, so this is
   mainly for ones waiting for the owner.

2. **After it passes, before it posts** (in the queue) — cancel the queued
   platforms:
   ```
   POST https://zarzoom.com/api/v1/posts/queue/<post_id>/cancel
   Authorization: Bearer ${ZARZOOM_API_KEY}
   ```
   `post_id` comes from the queue. This is PARTIAL by nature: each platform
   reports its own `outcome` (`cancelled` | `already_posting` | `already_posted`
   | `failed`) and `cancelled_count` says how many were actually stopped. Report
   the per-platform result — never say the whole post was cancelled when only
   some platforms were still pending. Something already posted cannot be un-posted.

Both require `api:write:content`.

---

## Tool: read the content calendar

**When to use:** "what's scheduled this week?" / "show my upcoming
posts" / "what's planned for Friday?"

**Call:**

```
GET https://zarzoom.com/api/v1/calendar?from=2026-06-19&to=2026-07-03
Authorization: Bearer ${ZARZOOM_API_KEY}
```

Optional query parameters:
- `from` / `to` (YYYY-MM-DD). Default window: today → today + 14 days.
- `limit` (1–100, default 50)
- `cursor` (opaque; `meta.next_cursor` is null on the last page)

`data` is the array of calendar items. Each carries `planned_date`,
`planned_time`, `content_type`, `status`, `platforms`, the copy
(`headline`, `hook`, `angle`, `cta`, `tone`, `key_points`, `hashtags`),
`viral_strength` (1–10), and — for videos — a 15-minute presigned
`video_url` plus `video_approval_status` + `duration_seconds`. Requires
scope `api:read:content`. Show the user a compact day-by-day list (date,
time, headline, status).

---

## Tool: override a calendar item

**When to use:** "change Friday's headline to …" / "add a note to that
post" / "only post the Tuesday item to LinkedIn and X."

**Call:**

```
PUT https://zarzoom.com/api/v1/calendar/<id>
Authorization: Bearer ${ZARZOOM_API_KEY}
Content-Type: application/json

{
  "worker_instructions": { "headline": "New headline", "hook": "New hook" },
  "user_notes": "Tighten the intro",
  "platforms_override": { "enabled": ["linkedin", "x"] },
  "override_reason": "agent edit"
}
```

Editable fields ONLY: `worker_instructions` (`headline`, `hook`, `angle`,
`cta`, `tone`, `hashtags`, `key_points`), `user_notes`,
`platforms_override`, `override_reason`. Any other field — including
`status` — is rejected with 400. You CANNOT set `status`: editing an item
that hasn't posted yet sets its status to `user_override`. Whether the
edited item is reviewed before it posts follows the workspace's review
setting. Posted / posting items can't be edited (403). This is a plain
update — no `Idempotency-Key` needed. Requires scope
`api:write:content`. The response `data` is the updated item (same shape
as the read).

---

## Tool: read analytics

**When to use:** "how are my posts doing?" / "best post of the month?"
/ "which platform is performing?"

**Three calls cover the analytics surface:**

```
# Overview — workspace-wide totals over a window
GET https://zarzoom.com/api/v1/me/stats/overview?window=30d
Authorization: Bearer ${ZARZOOM_API_KEY}
```

```
# Top performers — best articles and best videos in the window
GET https://zarzoom.com/api/v1/me/stats/top?window=30d&limit=5
```

```
# Per-platform breakdown — posts, reach, engagement per platform
GET https://zarzoom.com/api/v1/me/stats/by-platform?window=30d
```

Optional `window` parameter: `7d`, `30d`, `90d` or `all` (default
`30d`). Any other value returns 400. There is no `days` parameter.

Each analytics response is the standard envelope — read every figure
off `data`:
- **Overview:** `data.totals` holds `total_content_created`,
  `total_posts_published` (one per platform a post went to),
  `total_reach` (views) and `total_engagement` (likes + comments +
  shares + saves). `data.data_completeness` is `complete`, `partial`
  (the window starts before ZARZOOM has analytics for this workspace)
  or `empty`.
- **Top:** `data.top_articles` and `data.top_videos`, each up to
  `limit` items (1–10, default 5), ranked by reach. Each item has
  `post_id`, `title`, `slug`, `reach` and `engagement`. Shorts are not
  included.
- **By platform:** `data.platforms`, one entry per platform with
  `platform`, `posts_published`, `reach`, `engagement` and
  `followers_latest` (latest follower count, or null).

Translate numbers into plain English:
- "Your top article this month was [title], with X reach and Y
  engagements."
- "LinkedIn is your strongest platform — X engagements vs Y on Facebook."
- "Total engagements across all platforms: X."

Only report figures the API returned. Don't invent or estimate
anything it didn't return — there are no likes-only, impressions,
follower-change or previous-period figures, and top posts are not
split by platform.

---

## Tool: check per-post status

**When to use:** "did my [specific] post actually land on LinkedIn?"
or "what's happening with post X across platforms?"

**Call:**

```
GET https://zarzoom.com/api/v1/posts/<post_id>/status
Authorization: Bearer ${ZARZOOM_API_KEY}
```

`<post_id>` is a post `id` from the content lists (`GET /content/*`).
For a submission you just made, use **check the posting queue** instead.

Returns per-platform success / failure with platform URLs under `data`:
`data.status` is the roll-up (`posted`, `pending`, `failed` or
`partial`), and each `data.platforms[]` entry has `platform`, `status`
(`posted`, `pending`, `retrying` or `failed`), `posted_at`, `post_url`,
`error_code`, `next_attempt_at` and `retry_reason`.

---

## Tool: discover platforms

**When to use:** "which platforms am I connected to?" / "what fits on
Twitter vs Instagram?" / before submitting if the user hasn't picked
platforms.

**Call:**

```
GET https://zarzoom.com/api/v1/capabilities/platforms
Authorization: Bearer ${ZARZOOM_API_KEY}
```

Returns the discovery object under `data`: `data.platforms` is the
array of all 11 supported platforms, each with `connected` (boolean for
this workspace), `supports.{article,short,video}`, `limits`
(`max_text_chars`, `max_video_seconds`, `max_image_size_mb`,
`max_video_size_mb`, `images_per_post`), `requires_image` (true for
Instagram and Pinterest — they skip posts without an image, except
videos) and `structural_notes`. Each platform's `id` is the key to use
in `selected_platforms` (e.g. `x`, `google_business`).

Use this to tell the user which platforms will accept what content.
Particularly useful before submitting — call it once, then guide the
user on what fits.

---

## Handling errors

ZARZOOM's API uses a consistent error envelope:

```json
{
  "error": {
    "code": "validation_failed" | "unauthorized" | "key_expired" | "subscription_inactive" | "forbidden" | "ip_not_allowed" | "not_found" | "not_cancellable" | "schedule_conflict" | "upload_not_found" | "upload_not_in_workspace" | "idempotency_key_conflict" | "rate_limit_exceeded" | "internal_error",
    "message": "human-readable summary",
    "details": { /* structured extras */ },
    "request_id": "..."
  }
}
```

**Per-code recovery:**

- **`401 unauthorized`** — the `ZARZOOM_API_KEY` is missing, malformed,
  or revoked. Tell the user:
  > "Your ZARZOOM API key isn't working. Create a new one at
  > https://zarzoom.com/dashboard/api-keys and paste it into
  > `~/.openclaw/openclaw.json` under `skills.entries.zarzoom.env.ZARZOOM_API_KEY`."

- **`401 key_expired`** — the key has passed its expiry date. Same
  message as above: the user needs a new key.

- **`402 subscription_inactive`** — the workspace has no active ZARZOOM
  plan, so the API is closed. Tell the user to renew at
  https://zarzoom.com/dashboard/billing.

- **`403 forbidden`** — the key lacks the scope this endpoint needs
  (e.g. a read-only key trying to submit), or a calendar item is already
  posting / posted. For a missing scope, tell the user to create a key
  with the right scope at https://zarzoom.com/dashboard/api-keys (keys
  can't be changed after creation).

- **`403 ip_not_allowed`** — the key is limited to certain IP
  addresses and this machine isn't one of them. The user can create a
  key without an IP allowlist.

- **`404 not_found`** — the id doesn't exist in this workspace.

- **`409 not_cancellable`** — the submission is no longer `pending`;
  `error.details.current_status` says what it is now.

- **`400 validation_failed`** — read `error.details` (structured
  validation detail, e.g. an `issues` array of Zod-style problems, or a
  `field`). Summarise in plain English. Do NOT dump the raw detail.
  - Common causes: body too long, image mime type wrong, hashtag
    over 64 chars, image_alts length mismatch, a missing
    `Idempotency-Key` header on a content submit.

- **`422 upload_not_found`** — the `upload_key` you referenced has no
  bytes in R2. The presigned PUT in step 2 of the upload flow likely
  failed. Retry the presign + PUT.

- **`422 upload_not_in_workspace`** — the `upload_key` belongs to a
  different workspace's prefix. This usually means a copy-paste
  mistake; redo the presign for this workspace.

- **`422 idempotency_key_conflict`** — the same `Idempotency-Key` was
  used for a DIFFERENT request body within the last 24 hours. Generate
  a fresh UUID and retry.

- **`429 rate_limit_exceeded`** — read `Retry-After` (seconds). If it
  was a daily cap, `error.details` has `limit`, `used`, `reset_at` and
  `retry_after_seconds`, and `X-RateLimit-Reset` is an ISO timestamp.
  Tell the user when they can retry and which cap they hit. Don't
  auto-retry blindly; ask the user.

- **`5xx internal_error`** — ZARZOOM had a transient problem. Wait
  10 seconds and retry once. If it fails again, ask the user to wait
  and try later; share the `request_id` from the error envelope so
  support can trace it.

---

## Style notes for user-facing output

- **Be concrete, not chatty.** When a submission is created, tell the
  user the submission ID + the platforms + the status — three short
  lines. Don't recap their original request
  back at them.
- **Surface platform URLs whenever they exist** — `post_url` on the
  posting queue (`GET /posts/queue`) is the most valuable single piece
  of info for the user.
- **Translate dates into relative time when recent** ("2 hours ago",
  "yesterday") and absolute when older ("May 18, 2026"). The API
  returns ISO timestamps; you do the translation.
- **Never dump raw JSON to the user** unless they explicitly ask for
  it. Convert to natural language.
- **Tell users where to go on the dashboard.** Common destinations:
  - `https://zarzoom.com/my-content` — every post, where it
    is, and how to change it or send it again
  - `https://zarzoom.com/dashboard/approval` — where the owner approves
    posts when the workspace reviews posts first
  - `https://zarzoom.com/dashboard/connect-accounts` — connect social
    accounts
  - `https://zarzoom.com/dashboard/api-keys` — manage API keys
  - `https://zarzoom.com/dashboard/api-keys/docs` — full API reference

---

## More details

- Endpoint reference: see `reference/api-endpoints.md` in this skill folder.
- Error code reference: see `reference/error-codes.md`.
- Worked example transcripts: see `reference/examples.md`.
- ZARZOOM's full OpenAPI spec: `https://zarzoom.com/api/v1/openapi.json`
  — fetch this if you need a detail not covered above.

**Anything not covered here, default to:** consult the OpenAPI spec
above OR send the user to `https://zarzoom.com/dashboard/api-keys/docs`.
