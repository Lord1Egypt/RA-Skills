# Changelog

All notable changes to the ZARZOOM Skill for OpenClaw.

The format is loosely based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.0] — 2026-12-18

Published on ClawHub in place of 1.1.0, which was never published there. It includes everything listed under 1.1.0.

### Fixed
- Nobody at ZARZOOM reviews submissions. Every post, videos included, is checked automatically, usually within a minute. If the check is unsure, the workspace owner decides.
- A new submission comes back `pending`, not `approved`. Poll its status for the result.
- Added `hold`, which says why a submission is waiting for its owner and where to decide.
- Added `422 nothing_to_post` and the `platform_not_connected` reason.

## [1.1.0] — 2026-12-11

This release also includes the corrections written on 2026-08-15, which were never published (ClawHub still served 1.0.0).

### Added
- First published release of tools written after 1.0.0: create a post (`POST /posts`, with scheduling), validate a post, check the posting queue, cancel a post, read and edit the content calendar, and check API usage.

### Fixed (2026-12-11)
- Frontmatter: `emoji`, `requires`, `primaryEnv` and `envVars` moved under `metadata.openclaw`, where OpenClaw reads them. The validator checks the new shape.
- Compliance: submissions are no longer described as always reviewed by a person. Most are checked automatically within seconds and come back `approved`; anything the automatic check is unsure about (and every video) waits for a person; a review-first workspace also needs the owner's approval. The skill now handles both an `approved` and a `pending` 202.
- An empty `per_platform_status` now sends the user to connect accounts at `/dashboard/connect-accounts`.
- `per_platform_status` is eligibility only. Removed the claim that it gains `posted_at` / `post_url`; posting results come from `GET /posts/queue`.
- Analytics take `window=7d|30d|90d|all`, not `days` (which was ignored). Top posts: `limit` 1–10 (was documented as up to 50), ranked by reach. Removed figures the API never returns (follower change, likes, impressions, previous-period comparison, per-platform split of top posts).
- Limits: `/submissions` is 1–50, default 20 (was 1–100, default 50); content lists are 1–50 (was 1–100).
- Content lists return summaries only, oldest first by update time; use `since` for recent posts. Removed `until`, which the API ignores.
- Rate limits: 60 per minute is per key per endpoint and applies to every call. Daily caps per workspace: 40 content submits, 120 presigns, 200 calendar edits and cancels, the same on every plan. `X-RateLimit-Reset` is an ISO timestamp only on the daily caps; every 429 sends `Retry-After`.
- `Idempotency-Key` is only needed on content submits.
- Errors: added `key_expired`, `subscription_inactive`, `ip_not_allowed`, `not_found`, `not_cancellable`; removed the 403 "10 posts per 24h" cap and `service_unavailable`, neither of which exists.
- Added the `archived` submission status (a cancelled submission) and the queue's `retrying` status.
- Instagram, like Pinterest, skips posts without an image (videos excepted). Removed the non-existent `display_name` platform field.
- Calendar edits set the item to `user_override`; they don't re-enter compliance review.
- Examples corrected to match real responses. README tool list now covers create, validate, queue, cancel, calendar and usage.

### Fixed (2026-08-15)
- Corrected every limit that had drifted from the API: article body is 12,000 chars / 2,000 words (was documented as 20,000 / 3,000); images are max **5 MB** (was 30 MB); video caption is max **500 chars** (was 2,200); video mime types are MP4 / MOV (`video/quicktime`), not WebM.
- Removed `thumb_key` from the video tool — the API never accepted it (the upload was silently wasted).

### Changed (2026-08-15)
- Shorts with an image are captions: any non-empty text up to 150 words. Text-only shorts keep the 50–150-word range.
- `hashtags` on shorts and videos are now live server-side (they were documented ahead of the API; the API now accepts and posts them on every platform).
- Server-side: customer shorts and videos now genuinely publish to social platforms after approval (previously shorts reached only the ZARZOOM feed and video posts failed at captioning); attached short images post as native photo posts.

## [1.0.0] — 2026-08-14

### Added
- Initial release.
- Tool: submit an article to ZARZOOM's compliance pipeline (with optional images via the presigned R2 upload flow).
- Tool: submit a short (50–150 words, optional image).
- Tool: submit a video (MP4 / WebM, optional thumbnail).
- Tool: check the status of a submission (pending / approved / rejected) and read its per-platform eligibility.
- Tool: list the customer's submissions, filterable by status.
- Tool: list the customer's approved content (articles / shorts / videos).
- Tool: pull analytics — overview, top performers, per-platform breakdown.
- Tool: check per-post status across platforms after admin approval + engine fan-out.
- Tool: discover which platforms the customer has connected and what each one's limits are.
- Error-handling instructions for 401, 422, 429, 5xx responses with concrete recovery steps.
- README + reference guides for endpoint usage, error codes, and worked examples.

### Notes
- Authentication uses customer-managed `zarz_live_*` API keys — no OAuth.
- The Skill speaks only to `https://zarzoom.com/api/v1/*` over HTTPS.
- No data passes through ClawHub or any third-party server.
