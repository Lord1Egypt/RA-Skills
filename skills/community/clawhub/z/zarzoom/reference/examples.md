# Worked examples — ZARZOOM Skill conversations

These are illustrative transcripts showing what a user prompt looks
like, what API calls the Skill makes, and what natural-language
output the user receives. Replace placeholder UUIDs / URLs with the
real values from your test runs.

---

## Example 1 — Submit an article with one image

**User prompt:**
> Post an article titled "Morning coffee ritual" — first paragraph:
> "Every morning starts with a slow pour-over. The grind, the bloom,
> the patience." Add this picture I just took. Hit Facebook and LinkedIn.

**Skill action plan:**

1. Call `POST /api/v1/uploads/presign`
   ```json
   { "content_type": "image", "mime_type": "image/jpeg", "file_size_bytes": 1247829 }
   ```
   Returns `{ "data": { "upload_key": "uploads/abc-123/img-xyz.jpg", "upload_url": "https://...", "expires_at": "..." }, "meta": { ... } }`

2. PUT the image bytes to `data.upload_url` with `Content-Type: image/jpeg`.

3. Call `POST /api/v1/content/articles` with a fresh `Idempotency-Key` header
   ```json
   {
     "title": "Morning coffee ritual",
     "body": "<p>Every morning starts with a slow pour-over. The grind, the bloom, the patience.</p>",
     "image_keys": ["uploads/abc-123/img-xyz.jpg"],
     "selected_platforms": ["facebook", "linkedin"]
   }
   ```

4. Receives 202:
   ```json
   {
     "data": {
       "submission_id": "sub-456",
       "status": "pending",
       "message": "Submitted. Our automatic check is next: follow it at status_url.",
       "per_platform_status": [
         { "platform": "facebook", "eligible": true },
         { "platform": "linkedin", "eligible": true }
       ]
     },
     "meta": { "api_version": "1.0", "request_id": "..." }
   }
   ```

**Skill output to user:**

> Submitted (id `sub-456`). ZARZOOM is checking it automatically, which
> usually takes under a minute.
>
> Once it passes, it posts to **Facebook** and **LinkedIn** at the next
> available slot.
>
> You can track it at https://zarzoom.com/my-content.

If the workspace reviews posts first, add: "You'll need to approve it
in your ZARZOOM dashboard before it posts:
https://zarzoom.com/dashboard/approval."

---

## Example 2 — Submit a short with platforms that don't all fit

**User prompt:**
> Write a short about how I just hit 1,000 subscribers — exuberant,
> 50 words or so. Post everywhere I'm connected.

**Skill action plan:**

1. Call `GET /api/v1/capabilities/platforms` to find connected platforms.
2. Compose the text (~50 words, 312 characters).
3. Call `POST /api/v1/content/shorts` with a fresh `Idempotency-Key`
   ```json
   {
     "text": "Just hit 1,000 subscribers...[50 words]",
     "selected_platforms": ["facebook","linkedin","x","threads","bluesky","instagram"]
   }
   ```

4. Receives 202 with `status: "pending"` (the automatic check comes
   next) and a
   `per_platform_status` that marks three platforms ineligible:
   ```json
   [
     { "platform": "facebook",  "eligible": true },
     { "platform": "linkedin",  "eligible": true },
     { "platform": "threads",   "eligible": true },
     { "platform": "instagram", "eligible": false, "reason": "image_required",   "message": "Not posted to Instagram: Instagram requires an image." },
     { "platform": "x",         "eligible": false, "reason": "content_too_long", "message": "Not posted to X: content was 312 characters; X limit is 280." },
     { "platform": "bluesky",   "eligible": false, "reason": "content_too_long", "message": "Not posted to Bluesky: content was 312 characters; Bluesky limit is 300." }
   ]
   ```

**Skill output to user:**

> Submitted (id `sub-789`). It's being checked automatically before it
> posts.
>
> Will post to: Facebook, LinkedIn, Threads
>
> Skipping **Instagram** (it needs an image), and **X** and **Bluesky**
> (the text is 312 characters; their limits are 280 and 300). Want a
> shorter version for those?

---

## Example 3 — Check status after it passes

**User prompt:**
> What's the status of my morning coffee submission?

**Skill action plan:**

1. (If the user hasn't given an id) — call `GET /api/v1/submissions?limit=5`
   to find the most recent.
2. Call `GET /api/v1/submissions/sub-456`.

Returns:
```json
{
  "data": {
    "submission_id": "sub-456",
    "status": "approved",
    "reviewed_at": "2026-05-25T11:32:14Z",
    "per_platform_status": [
      { "platform": "facebook", "eligible": true },
      { "platform": "linkedin", "eligible": true }
    ]
  },
  "meta": { "api_version": "1.0", "request_id": "..." }
}
```

3. `per_platform_status` doesn't show posting results, so call
   `GET /api/v1/posts/queue?limit=20` and pick the recent rows for
   Facebook and LinkedIn:
```json
{
  "data": [
    { "post_id": "...", "platform": "facebook", "status": "posted",  "posted_at": "2026-05-25T11:34:01Z", "post_url": "https://facebook.com/.../posts/123", "error_code": null },
    { "post_id": "...", "platform": "linkedin", "status": "pending", "posted_at": null, "post_url": null, "error_code": null }
  ],
  "meta": { "api_version": "1.0", "request_id": "...", "next_cursor": null }
}
```

**Skill output to user:**

> "Morning coffee ritual" passed the check 2 hours ago.
>
> ✓ **Facebook** — posted: https://facebook.com/.../posts/123
>
> ⏳ **LinkedIn** — queued, not posted yet. I can check again in a few
> minutes.

---

## Example 4 — Submission rejected

**User prompt:**
> Did my last submission post?

**Skill action plan:**

1. `GET /api/v1/submissions?limit=1`.

Returns:
```json
{
  "data": [{
    "submission_id": "sub-bad",
    "status": "rejected",
    "rejection_reason_category": "not_posted",
    "rejection_notes": "A fault on our side stopped this from being posted. Please send it again."
  }],
  "meta": { "api_version": "1.0", "request_id": "...", "next_cursor": null }
}
```

**Skill output to user:**

> No, it didn't post. A fault on ZARZOOM's side stopped it.
>
> Shall I send it again? You can also see it here:
> https://zarzoom.com/my-content

---

## Example 5 — Analytics summary

**User prompt:**
> How did my posts do this month?

**Skill action plan:**

1. `GET /api/v1/me/stats/overview?window=30d`
2. `GET /api/v1/me/stats/top?window=30d&limit=3`
3. `GET /api/v1/me/stats/by-platform?window=30d`

**Skill output to user** (every figure comes straight from `data`):

> Last 30 days at a glance:
>
> - **24 posts published** (counted once per platform).
> - **52,140 total reach** (views).
> - **3,847 total engagements** (likes + comments + shares + saves).
>
> **Top articles by reach:**
> 1. "Morning coffee ritual" — 9,400 reach, 487 engagements
> 2. "Best podcast episodes" — 6,100 reach, 312 engagements
> 3. "Home office setup" — 5,800 reach, 290 engagements
>
> **Strongest platform:** LinkedIn (21,300 reach, 1,247 engagements,
> 1,920 followers).
> **Weakest:** Bluesky (900 reach, 43 engagements).

Don't add anything the API didn't return — no follower change, no
comparison with the previous period, no per-platform split of the top
posts.

---

## Example 6 — Rate-limit hit

**User prompt:**
> Submit this video.

**Skill action plan:**

1. Presign + PUT + `POST /api/v1/content/videos`.

Receives 429:
```json
{
  "error": {
    "code": "rate_limit_exceeded",
    "message": "Daily write limit of 40 reached for this workspace.",
    "details": {
      "limit": 40,
      "used": 40,
      "reset_at": "2026-05-26T00:00:00Z",
      "retry_after_seconds": 27384
    },
    "request_id": "..."
  }
}
```

**Skill output to user:**

> ZARZOOM's daily submit limit kicked in — your workspace has used all
> 40 submissions for today.
>
> The cap resets at **midnight UTC** (about 7 hours from now). The
> limit is the same on every plan. Want me to try again then?
>
> The video upload itself worked; only the submission didn't go
> through.

---

These transcripts are illustrative. Real OpenClaw output will vary
based on the user's prompt, conversational style, and model
temperature, but the API call sequence and the structural information
shown to the user should match these patterns.
