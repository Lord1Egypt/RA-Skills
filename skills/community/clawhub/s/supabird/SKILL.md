---
name: supabird
description: >-
  Schedule, draft and cross-post social media posts with SupaBird through its
  REST API (curl + API key): list social sets, save drafts, schedule posts on X,
  LinkedIn, Threads, Bluesky, Instagram, TikTok and Facebook Pages, read
  scheduled, published and draft posts, and generate post ideas. Use when the
  user wants to draft, schedule or review social posts with SupaBird. Requires a
  Paid SupaBird account (free trial) and an API key.
version: 1.0.2
metadata:
  openclaw:
    emoji: "\U0001F426"
    homepage: https://supabird.io
    primaryEnv: SUPABIRD_API_KEY
    requires:
      env:
        - SUPABIRD_API_KEY
      bins:
        - curl
    envVars:
      - name: SUPABIRD_API_KEY
        required: true
        description: SupaBird API key (starts with sb_live_). Create it in the SupaBird app at https://x.supabird.io under Profile > API & Apps. Needs a paid SupaBird account (free trial).
---

# SupaBird

SupaBird is a social media growth agent. Its REST API works on the user's own account: read posts, drafts, ideas, analytics and posting slots, save drafts, generate ideas, and schedule posts to the connected networks. Base URL: `https://api.supabird.io/v1`. Full reference: https://api.supabird.io/v1/docs. Machine-readable spec: https://api.supabird.io/v1/openapi.json (OpenAPI 3.1).

## Rules that apply to every task

1. **Never publish, schedule or unschedule without an explicit yes from the user.** Before any `POST /v1/posts`, `POST /v1/posts/{id}/schedule`, `DELETE /v1/posts/{id}`, reply to a comment or post, or slot change, show the exact text, the networks, the social set and the time, then wait for a yes. A yes covers only what you showed. Never send `post_now` unless the user asked to post right now.
2. **Prefer drafts.** When the user has not confirmed a time, save a draft with `POST /v1/drafts` and let them schedule it. Drafts are not published.
3. **Never ask for, print, log or commit the API key.** Read it from the `SUPABIRD_API_KEY` environment variable. If it is not set, tell the user to create a key in the SupaBird app (https://x.supabird.io) under Profile → API & Apps; the key is shown once and starts with `sb_live_`. Never put a key in a file that is committed.
4. **Retries can duplicate posts.** The API has no idempotency key. After a failed or timed-out `POST /v1/posts`, check `GET /v1/posts/scheduled` before sending it again.
5. **Do not claim what did not happen.** If a network is skipped (`cross_post.skipped`) or a post is still running, say so.

## Authentication

Send the key on every request, either way:

```bash
curl -s https://api.supabird.io/v1/me -H "Authorization: Bearer $SUPABIRD_API_KEY"
curl -s https://api.supabird.io/v1/me -H "X-API-Key: $SUPABIRD_API_KEY"
```

`GET /v1/me` is the connection test. It returns the account name, `x_username`, `plan`, `handles`, `social_sets_count` and `auth.type`. Use it first to check that the key works.

SupaBird is a paid app with a free trial; there is no free plan. It costs $9 a month or $72 a year. Without a plan or trial every call returns `402 plan_required` (or `credits_exhausted`). Tell the user to start or renew a plan in the app. Keys are made in the app; OAuth ("Connect SupaBird") exists only for apps SupaBird registers by hand, so use an API key.

## Social sets

A social set is one brand: its own X account plus its other connected networks. If the account has several sets, `POST /v1/posts` and `POST /v1/drafts` need a `social_set` (name, id or one of its handles), otherwise they return `409 social_set_required`. Reads accept `social_set` too and cover every set when it is omitted.

```bash
curl -s https://api.supabird.io/v1/social-sets -H "Authorization: Bearer $SUPABIRD_API_KEY"
curl -s https://api.supabird.io/v1/socials -H "Authorization: Bearer $SUPABIRD_API_KEY"
```

`/v1/socials` shows, per network, whether it is connected and ready (`needs_reconnect`, `on_for_new_posts`, `api_can_post`). Networks are connected in the SupaBird app, not through the API. Call it before targeting a network.

## Read endpoints (safe, no side effects)

| Endpoint | What it returns |
| --- | --- |
| `GET /v1/me` | The account behind the key |
| `GET /v1/social-sets`, `GET /v1/socials` | Sets and connected networks |
| `GET /v1/posts/scheduled` | Scheduled posts, newest first |
| `GET /v1/posts/published` | Published posts with their URLs |
| `GET /v1/posts/{id}` | One post with its URL on every network |
| `GET /v1/drafts` | Drafts, newest first |
| `GET /v1/saved-posts` | Saved ideas and posts (`source`: all, ideas_lab, video_to_posts, rewrite, content_machine) |
| `GET /v1/posting-slots` | The weekly slots and which are free (`date`, `days` 1-7) |
| `GET /v1/analytics/overview`, `GET /v1/reports/daily` | Analytics overview and daily report (may answer 202, see Async jobs) |

Lists are paginated: `?limit=20&cursor=<next_cursor>`. The response is `{"data": [...], "has_more": true, "next_cursor": "..."}`. Page size is 1-100 for scheduled, 1-25 for published, and 1-50 for drafts and saved posts. Social sets, socials and posting slots are not paginated.

```bash
curl -s "https://api.supabird.io/v1/posts/scheduled?limit=20" -H "Authorization: Bearer $SUPABIRD_API_KEY"
curl -s "https://api.supabird.io/v1/posts/published?limit=20" -H "Authorization: Bearer $SUPABIRD_API_KEY"
curl -s "https://api.supabird.io/v1/drafts?limit=20" -H "Authorization: Bearer $SUPABIRD_API_KEY"
curl -s "https://api.supabird.io/v1/posting-slots?days=3" -H "Authorization: Bearer $SUPABIRD_API_KEY"
```

## Save a draft (does not publish)

```bash
curl -s -X POST https://api.supabird.io/v1/drafts \
  -H "Authorization: Bearer $SUPABIRD_API_KEY" -H "Content-Type: application/json" \
  -d '{"text": "Three things I would tell myself before my first launch.", "networks": ["x", "linkedin"]}'
```

Body: `text` (up to 25,000 characters) or `thread` (1-25 items), optional `networks`, `social_set` (one string), `platform_texts` (a different text per network), `media_ids`, `media_urls`, `threads_topic_tag`, `community_id`. A draft takes no time and no `tiktok` object. The response is `201` with the draft and `warnings` for networks that could not take the files.

## Schedule a post (needs the user's yes first)

```bash
curl -s -X POST https://api.supabird.io/v1/posts \
  -H "Authorization: Bearer $SUPABIRD_API_KEY" -H "Content-Type: application/json" \
  -d '{"text": "Our new API docs are live.", "networks": ["x", "linkedin"], "scheduled_at": "2027-01-15T09:00:00Z"}'
```

Send exactly one of `scheduled_at` (ISO 8601, in the future, at most a year ahead), `next_slot` (the next free slot within 8 days) or `post_now`. `networks` defaults to X only; values are `x`, `linkedin`, `threads`, `bluesky`, `instagram`, `tiktok`, `facebook` or `all`. Other fields: `thread[]`, `platform_texts`, `media_ids` / `media_urls` (up to 20 files in all), `social_set` (a string, or up to 10 strings to send one copy per set), `tiktok`.

- **TikTok** needs a `tiktok` object with `privacy` and `music_consent: true`. Ask the user who can see the post; never pick the privacy for them.
- **Instagram** needs an image or video. Media limits differ per network; see https://api.supabird.io/v1/docs/media.
- A network that cannot take the post is skipped and reported in `cross_post.skipped`; if X rejects the media the whole call fails with `422 media_not_supported` and nothing is scheduled.
- A draft can be scheduled as it is with `POST /v1/posts/{id}/schedule` and the body `{"scheduled_at": "..."}` or `{"next_slot": true}` (also exactly one time field). It does not take `text`, `media_ids` or `social_set`.
- To cancel a queued post: `DELETE /v1/posts/{id}`. The post goes back to Drafts. Do it only when the user asks.

The `201` response has `id`, `status`, `scheduled_at` and `cross_post` (requested, posted, skipped, warnings, `published_urls`). Show the URLs to the user when they exist.

## Generate ideas (async)

```bash
curl -s -X POST https://api.supabird.io/v1/ideas \
  -H "Authorization: Bearer $SUPABIRD_API_KEY" -H "Content-Type: application/json" \
  -d '{"writing_style": "myStyle", "idea_source": "user", "number_of_posts": 10, "instructions": "Lessons from building in public. Short and direct."}'
```

`writing_style` is required (`myStyle` or `creators`; for `creators` add `idea_source: "creator"` and up to 10 `creators` usernames). `number_of_posts` is 5-20. It always returns `202 {"job_id": "..."}`. Per SupaBird's pricing each idea costs $0.01, so tell the user the cost (10 ideas = $0.10) and wait for a yes before the call.

## Async jobs

Calls that take longer than about 20 seconds answer `202 {"job_id": "..."}` instead of the result. This applies to `/v1/ideas` always, and sometimes to `POST /v1/posts`, `POST /v1/posts/{id}/schedule`, the analytics and the daily report. Poll `GET /v1/jobs/{job_id}` about every 10 seconds until `status` is `completed` or `failed`; the result is in `posts` or `result`, a failure in `error`. Stop after about 3 minutes, tell the user the job is still running and give the `job_id`. Never start the same call again to speed it up: a post would be duplicated and an idea job charged twice. Jobs are kept for 1 hour.

## Media

`POST /v1/media` with `{"type": "image"}` (or `video`) creates an upload link; upload the files to its `upload_url` as multipart/form-data (field `images`, up to 20), then pass the media `id` in `media_ids`. Uploads expire after 2 hours. For public images, `media_urls` is simpler. Read `how_to_upload` in the response and https://api.supabird.io/v1/docs/media before uploading video.

## Limits and errors

- **Rate limit:** 60 requests a minute per key, 20 of them writes. Over it the API answers `429` with a `Retry-After` header (seconds): wait that long, then retry. `X-RateLimit-Limit` and `X-RateLimit-Remaining` are sent on responses.
- Errors are JSON: `{"error": "<code>", "message": "<text>"}`.
- `401 missing_credentials` / `invalid_api_key`: the key is missing or wrong (revoked keys stop on the next request).
- `402 plan_required` / `credits_exhausted`: the account needs a Pro plan or trial, or more credits. Tell the user; do not retry.
- `409 social_set_required`: the account has several sets, ask which. `409 social_set_paused`, `409 no_free_slot`, `409 already_scheduled`: report it.
- `413 payload_too_large`: the body is over 256 KB.
- `422 media_expired`, `media_too_many`, `media_not_supported`, `request_failed`: report the message.
- `500` / `503`: wait and retry a read; for a write, check what exists before retrying.

## Not available

No webhooks (poll the list endpoints; items carry a stable `id` and `created_at`), no edit or delete of drafts and posts (only unschedule) and no per-post metrics. Do not invent endpoints. The API also has Content Machine searches, Discover searches and comment endpoints that this skill does not describe: read https://api.supabird.io/v1/openapi.json before calling them, ask before anything that uses credits, and never send a reply without an explicit yes. For search, writing and analytics tools driven by an AI agent, use the SupaBird MCP server (`https://api.supabird.io/mcp`, OAuth, no key) from an MCP-capable client.
