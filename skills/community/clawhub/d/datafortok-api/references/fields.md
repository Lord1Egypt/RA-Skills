# DataForTok result fields

Source: https://datafortok.com/docs/tiktok-profile and https://datafortok.com/docs/tiktok-video (checked 2026-12-15).

## Job (every endpoint)

| Field | Meaning |
|---|---|
| `id`, `statusUrl` | Job id; `GET https://api.datafortok.com` + `statusUrl` reads it (free) |
| `status` | `queued`, `running`, `succeeded`, `failed` |
| `mode` | `live` (real data, charged) or `test` (sandbox key, sample data, free) |
| `results` | Array; one item for profile and video |
| `unavailable` | `null`, or `{reason: "not_found" | "private", message}` when TikTok had no data (job still succeeded, charged as one result) |
| `error` | `null`, or `{code, message}` on a failed job (`upstream_error`, `internal`; not charged) |
| `creditsCharged` | Credits this job cost |
| `resultsExpireAt` | Results are kept 30 days after the job was created |

## Profile (`POST /v1/tiktok/profile`, body `{"username": ...}`)

| Field | Type | Notes |
|---|---|---|
| `username` | string | Lowercase, no @ |
| `nickname` | string | Display name |
| `followers` | int | Exact |
| `following` | int | Exact |
| `likes` | int | Total likes received on all the profile's videos, exact |
| `videos` | int | Public videos posted, exact |
| `verified` | bool | Verified badge |
| `private` | bool | Private account (its card is still returned) |
| `bio` | string | Empty string when none |
| `avatarUrl` | url | Expires 47-48 h after the fetch |
| `id` | string | Numeric user id; stays the same when the username changes |

## Video (`POST /v1/tiktok/video`, body `{"url": ...}`)

| Field | Type | Notes |
|---|---|---|
| `id` | string | Numeric post id |
| `type` | `video` \| `photo` | Photo posts are slideshows; they have `images` and null duration/size |
| `url` | url | Canonical post URL |
| `description` | string | Caption incl. hashtags and mentions |
| `createdAt` | ISO 8601 UTC | When it was posted |
| `author` | object | `id`, `username`, `nickname`, `avatarUrl`, `verified` |
| `stats` | object | `plays`, `likes`, `comments`, `shares`, `saves`: at fetch time, **rounded by TikTok** once large |
| `durationSeconds`, `width`, `height` | int \| null | null for photo posts |
| `coverUrl`, `playUrl`, `downloadUrl` | url \| null | Expire ~48 h after the fetch |
| `images` | array \| null | `{url, width, height}` for photo posts |
| `music` | object \| null | `id`, `title`, `authorName`, `original` (true = original sound), `album`, `playUrl` (~6 h), `durationSeconds` |
| `hashtags` | string[] | Without `#` |
| `mentions` | object[] | `{username, userId}` |
| `language`, `region` | string \| null | As TikTok reports them |
| `location` | object \| null | Tagged place: `name`, `address`, `city` |
| `adAuthorized` | bool | The author allowed the post in ads; does not mean it is a paid ad |
| `pinned` | bool \| null | Only meaningful in a profile's video list |

## Derived metrics used by the workflow skills

- Like rate = `likes / plays`.
- Engagement rate (per play) = `(likes + comments + shares + saves) / plays`.
- Likes per video (profile) = `likes / videos`: a lifetime average, not recent performance.
- Follower-to-following ratio = `followers / following`.

State that these use TikTok's rounded counts and are approximate for large videos.
