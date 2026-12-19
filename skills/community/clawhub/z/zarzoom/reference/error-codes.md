# ZARZOOM API error codes

Every ZARZOOM API error response uses this envelope:

```json
{
  "error": {
    "code": "<machine-readable>",
    "message": "<human-readable>",
    "details": { /* structured extras, when there are any */ },
    "request_id": "<uuid>"
  }
}
```

The `request_id` is what ZARZOOM support needs to trace an error.

## Per-code recovery

### 400 / `validation_failed`

The request failed validation. `details.issues` is an array of
Zod-style issues — each has `path`, `code`, `message`. Length and
word-count failures carry `details.field` instead.

**Recovery:** read the issues, summarise in plain English for the
user, ask them to revise. Common cases:
- Title or body too long → ask the user to shorten.
- Image alt-text length mismatch with image_keys → either supply alts
  for every image or drop the alts array entirely.
- Hashtag > 64 chars → trim it.
- `image_keys` exceeds 10 entries → split into multiple submissions.
- A `limit` outside the allowed range (e.g. above 50 on
  `/submissions` or `/content/*`, above 10 on `/me/stats/top`) → use a
  smaller value.
- Missing `Idempotency-Key` header on a content submit → add a fresh
  UUID and retry.

### 401 / `unauthorized`

The API key is missing, malformed, revoked, or rejected. This usually
means `ZARZOOM_API_KEY` is unset or stale.

**Recovery:** tell the user verbatim:

> "Your ZARZOOM API key isn't working. Create a new one at
> https://zarzoom.com/dashboard/api-keys and paste it into your
> `~/.openclaw/openclaw.json` under
> `skills.entries.zarzoom.env.ZARZOOM_API_KEY`."

### 401 / `key_expired`

The key has passed its expiry date.

**Recovery:** same message as `unauthorized` — the user needs a new key.

### 402 / `subscription_inactive`

The workspace has no active ZARZOOM plan, so every API call is
refused.

**Recovery:** tell the user to renew their plan at
https://zarzoom.com/dashboard/billing.

### 403 / `forbidden`

The key is valid but lacks the scope this endpoint needs (for example
a read-only key trying to submit), or a calendar item can't be edited
because it is already posting or posted.

**Recovery:** for a missing scope, tell the user to create a new key
with the right scope at /dashboard/api-keys (scopes can't be changed
on an existing key). For a posted calendar item, there is nothing to
edit.

### 403 / `ip_not_allowed`

The key only works from certain IP addresses, and this machine isn't
one of them.

**Recovery:** tell the user; they can create a key without an IP
allowlist.

### 404 / `not_found`

The id doesn't exist in this workspace.

**Recovery:** check the id (list the submissions, content or queue to
find the right one).

### 409 / `not_cancellable`

`POST /submissions/{id}/cancel` on a submission that can't be withdrawn.
`details.current_status` says what it is now.

**Recovery:** if it is `pending`, it is still being prepared: try again
in two minutes. If it is `approved`, cancel the queued platforms instead
with `POST /posts/queue/{post_id}/cancel`.

### 422 / `nothing_to_post`

None of the platforms named in `selected_platforms` can take this post.
Nothing was created.

**Recovery:** tell the user the reason for each platform, then change the
post, choose other platforms, or connect the account at
https://zarzoom.com/dashboard/connect-accounts.

### 422 / `upload_not_found`

The `image_keys[]` or `video_key` references an R2 key that has no
bytes (the PUT to the presigned URL never landed, or the key was
never minted).

**Recovery:** retry the presign + PUT for the affected key, then
resubmit with the new key.

### 422 / `upload_not_in_workspace`

The upload key belongs to a different workspace's prefix
(`uploads/<other-ws-id>/...`).

**Recovery:** mint a fresh presign on this workspace. Don't try to
reuse keys across workspaces.

### 422 / `idempotency_key_conflict`

The same `Idempotency-Key` was used for a different request body
within the last 24 hours. ZARZOOM detects body drift via SHA-256.

**Recovery:** generate a fresh UUID v4 and retry.

### 429 / `rate_limit_exceeded`

One of these limits was hit:
- the per-key limit of 60 requests per minute (counted per method and
  path), or the workspace ceiling of 6,000 requests per hour;
- a daily workspace cap: 40 content submits, 120 presigns, or 200
  calendar edits and cancels. Daily caps reset at midnight UTC and are
  the same on every plan.

Every 429 sends `Retry-After` (seconds). A daily-cap 429 also sends
`X-RateLimit-Limit`, `X-RateLimit-Remaining` and `X-RateLimit-Reset`
(ISO 8601), and `details` holds `limit`, `used`, `reset_at` and
`retry_after_seconds`.

**Recovery:** tell the user when they can retry (translate
`Retry-After` or `reset_at` to a relative time). Don't auto-retry
blindly — ask before the next attempt.

### 5xx / `internal_error`

ZARZOOM had a transient problem. Retry once after 5–10 seconds. If it
fails again, surface the `request_id` to the user so they can quote
it to support.

## Always surface

When telling the user about ANY error:

- The friendly **what** ("your key isn't working", "image upload
  didn't land").
- The friendly **what to do next** (concrete URL or action).
- If the error is unrecoverable, share the `request_id` so ZARZOOM
  support can trace it.

Never dump raw JSON to the user. Translate.
