# API reference

This skill calls Seedance 2.6 through the tokenra.io asynchronous video API (model ID: `doubao-seedance-2-6-261215`). The script `scripts/seedance26.py` already wraps the requests, polling, and downloads below; read this document when troubleshooting or when you need to write a request by hand.

## Endpoints

```text
Submit task   POST https://tokenra.io/v1/video/generations
Query task    GET  https://tokenra.io/v1/video/generations/{task_id}
Verify key    GET  https://tokenra.io/v1/models
Live pricing  GET  https://tokenra.io/api/pricing      (public, no key needed)
Site status   GET  https://tokenra.io/api/status       (public, no key needed)
```

Both submitting and querying need these headers:

```text
Authorization: Bearer YOUR_API_KEY
Content-Type: application/json
```

The video URL returned when a task completes (`result_url`) is a temporary link with an expiry time — download it promptly; downloading it does not need a key.

> tokenra.io has no file upload endpoint. Media must be publicly accessible http(s) URLs.

## Submit request body fields

The script sends top-level fields (the gateway reads these fields):

| Field | Type | Description |
|---|---|---|
| `model` | string | Always `doubao-seedance-2-6-261215` |
| `prompt` | string | Prompt. Every route requires a non-empty prompt |
| `resolution` | string | `720p`, `1080p`, `4k` (default `720p`; there is no 480p or 2k) |
| `ratio` | string | `21:9`, `16:9`, `4:3`, `1:1`, `3:4`, `9:16`, `adaptive` (script default `16:9`; first-frame, first-and-last-frame, edit, and extend are fixed to `adaptive`) |
| `duration` | integer | Whole seconds from `4` to `30`, or `-1` (auto, the model decides the length). When omitted, the upstream defaults to 5; edit tasks accept only `-1` or omitted |
| `generate_audio` | boolean | Whether to generate an audio track, default `true` |
| `watermark` | boolean | Whether to add an "AI generated" watermark, default `false` |
| `output_format` | string | `mp4` (default) or `mov` (recommended for edit and extend) |
| `seed` | integer | Random seed (optional) |
| `return_last_frame` | boolean | When `true`, the result includes a last-frame image link |
| `image_urls` | string[] | Reference images; each is treated as `reference_image`; combined with `image_with_roles`, at most 30 images |
| `image_with_roles` | object[] | Images with roles: `{"url": "…", "role": "first_frame" / "last_frame" / "reference_image"}` |
| `video_urls` | string[] | Reference videos, the source video for edit, or the source video for extend; at most 10 |
| `audio_urls` | string[] | Reference audio; at most 10 |
| `omni_reference_task_type` | string | `auto` (default), `reference`, `edit`, `extend` |

Validation rules (checked by the gateway at submission; an invalid request returns HTTP 400 directly, creates no task, and charges nothing):

- `image_with_roles` and `image_urls` are mutually exclusive: when `image_with_roles` is present, only it is used; otherwise every `image_urls` entry is treated as a reference image.
- `image_with_roles` allows at most one `first_frame` and one `last_frame`; `last_frame` requires a `first_frame`.
- When `first_frame` / `last_frame` is present, `video_urls` and `audio_urls` cannot be included.
- For first-frame, first-and-last-frame, `edit`, and `extend`, `ratio` can only be `adaptive` (or omitted).
- `edit` and `extend` need at least one entry in `video_urls`.
- For `edit`, `duration` can only be `-1` or omitted (a positive number is rejected).
- Images in total (`image_urls` + `image_with_roles`) ≤ 30, videos ≤ 10, audio ≤ 10.
- `draft` / `draft_task_id` are not supported and are rejected if sent.
- The gateway maps `ratio` to the upstream `size` internally; the script sends only `ratio`.

## About the content array (important)

The TokenRa Seedance 2.6 introduction page example uses a `content` array (`text` plus `image_url` / `video_url` / `audio_url` items). The current gateway only reads the first `text` item in `content` as the prompt and **does not** map the image, video, or audio items in `content` to media. Put media in the top-level fields (`image_urls` / `image_with_roles` / `video_urls` / `audio_urls`) as the script does, and put the prompt in the top-level `prompt` field.

## Fields sent by each route

| Route | omni_reference_task_type | Media fields | Aspect ratio | Duration |
|---|---|---|---|---|
| Text to video `generate` | omitted | none | `--ratio` (default 16:9) | `--duration` (default 5) |
| Image to video `animate` | omitted | `image_with_roles: [{url, role: first_frame}]` | `adaptive` | `--duration` (default 5) |
| First and last frame `frames` | omitted | `image_with_roles: [{url, role: first_frame}, {url, role: last_frame}]` | `adaptive` | `--duration` (default 5) |
| Reference to video `reference` | `reference` | `image_urls` / `video_urls` / `audio_urls` | `--ratio` (default 16:9) | `--duration` (default 5) |
| Video editing `edit` | `edit` | `video_urls[0]` is the source video; `--videos` / `--images` / `--audios` may add more | `adaptive` | `-1` (follows the source video) |
| Video extension `extend` | `extend` | `video_urls: [source video]` | `adaptive` | `--duration` (default 5) |

The script explicitly sends `resolution`, `generate_audio`, `watermark`, and `output_format` on every request so it never falls back to an unwanted default.

## Submit response

HTTP 200 returns the task ID (the script reads `task_id`, falling back to `id`):

```json
{
  "id": "task_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
  "task_id": "task_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
  "object": "video",
  "model": "doubao-seedance-2-6-261215",
  "status": "queued",
  "progress": 0,
  "created_at": 1797696775
}
```

## Query response

`GET /v1/video/generations/{task_id}` returns the generic task format:

```json
{
  "code": "success",
  "message": "",
  "data": {
    "created_at": 1797696775,
    "updated_at": 1797696967,
    "task_id": "task_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
    "action": "textGenerate",
    "status": "SUCCESS",
    "fail_reason": "",
    "result_url": "https://.../video.mp4",
    "submit_time": 1797696775,
    "start_time": 1797696780,
    "finish_time": 1797696967,
    "progress": "100%",
    "data": { "...raw upstream task response..." }
  }
}
```

- `data.status`: `NOT_START` → `SUBMITTED` → `QUEUED` → `IN_PROGRESS` → `SUCCESS` or `FAILURE`.
- `data.result_url`: the downloadable video URL after success (a temporary link).
- `data.progress`: for example `"10%"`, `"50%"`, `"100%"`.
- `data.fail_reason`: the failure reason.
- `data.data`: the raw task response returned by the upstream, like:

```json
{
  "code": 200,
  "data": {
    "id": "task_01...",
    "status": "completed",
    "progress": 100,
    "usage": {"completion_tokens": 87300},
    "result": {
      "videos": [{"url": ["https://.../video.mp4"]}],
      "last_frame_url": "https://.../last.png"
    }
  }
}
```

How the script reads them:

- Settled tokens: `data.data.data.usage.completion_tokens` (falls back to `total_tokens` when missing).
- Last frame: `data.data.data.result.last_frame_url` (returned only when `return_last_frame: true`).
- Video URL: prefers `data.result_url`, falling back to `data.data.data.result.videos[0].url` (`url` may be an array; take the first entry).

## Failed tasks

- The failure reason is in `data.fail_reason`; when it is empty, the script reads `data.data.data.error.message`.
- Failed tasks are not charged for generation; the quota pre-charged at submission is refunded.

## Billing rules (TokenRa)

- Billed by tokens: settlement `quota = tokens × model_ratio × group ratio × (this resolution's price / 720p price)`; 1 USD = 500,000 quota.
- This resolution's price comes from `video_resolution_prices` in the live pricing table (USD per 1M tokens).
- Pre-charge at submission: `model_ratio / 2 × 500,000 × group ratio × (this resolution's price / 720p price)` quota, which is `model_ratio / 2 × group ratio × resolution multiplier` in USD; it does not vary with duration.
- After completion the charge is settled on actual tokens, refunding any excess and charging any shortfall.

For concrete numbers, the estimation formula, and measured examples, see [Pricing](pricing.md).

## Error responses

Common HTTP status codes and error bodies:

| HTTP | Example error codes | Meaning |
|---|---|---|
| 400 | `invalid_resolution` / `invalid_size` / `invalid_duration` / `invalid_image_roles` / `missing_video` / `too_many_images` / `draft_not_supported` / `task_not_exist` | Invalid parameters, or the task does not exist |
| 401 | `Invalid token` | Invalid or expired key |
| 403 | `insufficient_user_quota` | Insufficient balance, or the group has no access |
| 404 | `model_not_found` | Model unavailable |
| 429 | — | Too many requests or saturated upstream load |
| 5xx | — | Service temporarily unavailable |

The error body is usually `{"error": {"message": "…", "code": "…"}}` or `{"message": "…", "code": "…"}`; the script prints `message` and `code` and adds a hint. See [Errors and recovery](errors-and-recovery.md) for details.
