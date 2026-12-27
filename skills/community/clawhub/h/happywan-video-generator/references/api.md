# API reference

This skill generates videos through the tokenra.io HappyWan video API. The script `scripts/happywan.py` already wraps the requests, polling, and downloads below; read this document when troubleshooting or when you need to write a request by hand.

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

The video URL returned when a task completes (`result_url`) is a signed direct link to object storage; downloading it does not need a key.

> tokenra.io has no file upload endpoint. Media must be publicly accessible http(s) URLs.

## Request body fields

| Field | Type | Description |
|---|---|---|
| `model` | string | Always `happywan` |
| `prompt` | string | Scene description. Required when there is no media; optional when media is provided |
| `images` | array | Image links. Items can be plain URL strings or `{"url": "…", "role": "…"}` objects |
| `videos` | array | Video links (reference videos, the source video for editing or extension) |
| `audios` | array | Audio links (reference audio) |
| `reference_task_type` | string | Optional: `auto` (default), `reference`, `edit`, `extend`. The script sends `reference`, `edit`, and `extend` explicitly for those routes |
| `resolution` | string | `480p`, `720p`, `1080p` (case-insensitive) |
| `ratio` | string | `16:9`, `9:16`, `4:3`, `3:4`, `1:1`, `21:9`, `adaptive` (upstream default `adaptive`) |
| `duration` | integer | `-1` (smart duration) or a whole number of seconds from `2` to `45`. Upstream default `-1`; the script sends `5` by default |
| `generate_audio` | boolean | Whether to generate an audio track, default `true` (same price either way) |
| `output_format` | string | `mp4` or `mov` |
| `return_last_frame` | boolean | When `true`, the result includes a last-frame image link |
| `watermark` | boolean | Whether to add a watermark, default `false` |
| `seed` | integer | Random seed (optional) |

The upstream defaults (when fields are omitted) are 1080p, smart duration `-1`, `ratio: adaptive`, audio on, and MP4. The script always sends resolution, duration, the audio switch, watermark, and format explicitly so a request never falls into unwanted defaults.

## Image roles (`role`)

- Plain URL array: with only 1 image it defaults to the first frame (`first_frame`); with 2 or more images they default to reference images (`reference_image`).
- First-and-last-frame requests must pass `role` explicitly: `first_frame`, `last_frame`.
- With video/audio, or when `reference_task_type` is `reference` / `edit` / `extend`, a single image is mapped to `reference_image` automatically; the script sends `{"url": …, "role": "reference_image"}` explicitly on the reference and edit routes.
- First-and-last-frame roles (`first_frame` / `last_frame`) cannot be mixed with reference media.

## Fields sent by each route

| Route | reference_task_type | Media fields | Aspect ratio | Duration |
|---|---|---|---|---|
| Text to video | omitted (auto) | none | `--ratio` (default 16:9) | `--duration` (default 5) |
| Image to video | omitted (auto) | `images: [url]` | omitted (follows the image) | `--duration` (default 5) |
| First and last frame | omitted (auto) | `images: [{url, role: first_frame}, {url, role: last_frame}]` | omitted (follows the images) | `--duration` (default 5) |
| Reference to video | `reference` | `images` (reference_image), `videos`, `audios` | `--ratio` (default 16:9) | `--duration` (default 5) |
| Video editing | `edit` | `videos: [source video, extras…]`, `images`, `audios` | fixed `adaptive` | fixed `-1` |
| Video extension | `extend` | `videos: [source video]` | fixed `adaptive` | total duration of the returned file (2–45, must exceed the source video) |

### Text-to-video example

```json
{
  "model": "happywan",
  "prompt": "A small bakery in the early morning. The camera moves from the street through the open shop door and pushes in on a tray of freshly baked croissants.",
  "resolution": "480p",
  "ratio": "9:16",
  "duration": 5,
  "generate_audio": true,
  "watermark": false,
  "output_format": "mp4"
}
```

### Image-to-video example

```json
{
  "model": "happywan",
  "prompt": "A small dog looks up, blinks, and runs toward the camera through tall grass.",
  "images": ["https://example.com/opening.png"],
  "resolution": "480p",
  "duration": 5,
  "generate_audio": true,
  "watermark": false,
  "output_format": "mp4"
}
```

### First-and-last-frame example

```json
{
  "model": "happywan",
  "prompt": "Furniture appears piece by piece in the empty room as daylight slowly turns to dusk.",
  "images": [
    {"url": "https://example.com/room-empty.png", "role": "first_frame"},
    {"url": "https://example.com/room-furnished.png", "role": "last_frame"}
  ],
  "resolution": "480p",
  "duration": 6,
  "generate_audio": true,
  "watermark": false,
  "output_format": "mp4"
}
```

### Reference-to-video example

```json
{
  "model": "happywan",
  "prompt": "The woman in image 1 unpacks the blue kettle from image 2 and pours tea. The camera moves like video 1, and the pacing follows audio 1.",
  "reference_task_type": "reference",
  "images": [
    {"url": "https://example.com/woman.png", "role": "reference_image"},
    {"url": "https://example.com/kettle.png", "role": "reference_image"}
  ],
  "videos": ["https://example.com/move.mp4"],
  "audios": ["https://example.com/rhythm.mp3"],
  "resolution": "480p",
  "ratio": "16:9",
  "duration": 8,
  "generate_audio": true,
  "watermark": false,
  "output_format": "mp4"
}
```

### Video-editing example

```json
{
  "model": "happywan",
  "prompt": "Replace the coat with the red coat from image 1. Keep the person, action, background, and camera unchanged.",
  "reference_task_type": "edit",
  "videos": ["https://example.com/source.mp4"],
  "images": [{"url": "https://example.com/jacket.png", "role": "reference_image"}],
  "resolution": "480p",
  "ratio": "adaptive",
  "duration": -1,
  "generate_audio": true,
  "watermark": false,
  "output_format": "mp4"
}
```

### Video-extension example

```json
{
  "model": "happywan",
  "prompt": "The boat reaches the island. Passengers step onto the beach, look up at the lighthouse, and the lighthouse lights up.",
  "reference_task_type": "extend",
  "videos": ["https://example.com/clip.mp4"],
  "resolution": "480p",
  "ratio": "adaptive",
  "duration": 15,
  "generate_audio": true,
  "watermark": false,
  "output_format": "mp4"
}
```

## Count limits

| Media | Limit |
|---|---|
| Images | 50 |
| Videos (reference route) | 10 |
| Videos (edit route) | 1 source video + up to 9 extra reference videos |
| Audio clips | 10 |
| Extension route | 1 source video only |

The script checks these limits before submitting and exits with status code 1 when exceeded.

## Submit response (HTTP 200)

```json
{
  "id": "task_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
  "task_id": "task_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
  "object": "video",
  "model": "happywan",
  "status": "queued",
  "progress": 0,
  "created_at": 1797674480
}
```

Save the `task_id` to query the task.

## Query response (HTTP 200)

```json
{
  "code": "success",
  "message": "",
  "data": {
    "created_at": 1797674480,
    "updated_at": 1797674520,
    "task_id": "task_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
    "action": "generate",
    "status": "SUCCESS",
    "fail_reason": "",
    "result_url": "https://…/happywan.mp4",
    "submit_time": 1797674480,
    "start_time": 1797674485,
    "finish_time": 1797674520,
    "progress": "100%",
    "data": {
      "id": "…",
      "status": "completed",
      "data": [
        {
          "url": "https://…/happywan.mp4",
          "last_frame_url": "https://…/happywan_last.jpg"
        }
      ],
      "usage": {
        "input_video_duration": 0,
        "output_video_duration": 5,
        "duration": 5
      }
    }
  }
}
```

- `status` values: `NOT_START`, `SUBMITTED`, `QUEUED`, `IN_PROGRESS` are in progress; `SUCCESS` and `FAILURE` are terminal.
- `progress` is a string: `10%` (submitted), `20%` (queued), `30%` (generating), `100%` (done).
- `result_url` is the finished video URL; `data.data[0].url` is the raw field carrying the same URL. `data.data[0].last_frame_url` appears only when `return_last_frame: true` was sent.
- `data.usage.input_video_duration` and `data.usage.output_video_duration` are the actual seconds used for billing (fall back to `usage.duration` when missing).
- The gateway updates status by polling the upstream in the background; right after submission a query may still say `QUEUED`, which is normal.

## Error responses

Gateway error bodies come in two shapes:

```json
{"code": "invalid_duration", "message": "duration must be -1 or between 2 and 45 seconds", "data": null}
```

```json
{"error": {"code": "", "message": "Invalid token (request id: …)", "type": "new_api_error"}}
```

| HTTP | Meaning | What to do |
|---|---|---|
| 400 | Invalid parameters or content blocked by the upstream | Adjust the parameter per `message` and submit again (`task_not_exist` means the task ID does not exist or does not belong to this account) |
| 401 | Key invalid, expired, or missing | Run `python scripts/happywan.py init` to configure the key again |
| 403 | Key lacks permission, or the account balance is insufficient (`insufficient_user_quota` / `pre_consume_token_quota_failed`) | Top up in the tokenra.io console at https://tokenra.io/ if the balance is low; otherwise check whether the key is disabled and whether the group has access to happywan |
| 429 | Too many requests, or the group's upstream load is saturated | Retry later |
| 500 | Internal server error | Retry later |
| 503 | Upstream channel error (including upstream balance exhaustion rewritten as 503) | Retry later |

Common 400 error codes:

| code | Example message | Meaning |
|---|---|---|
| `invalid_resolution` | `resolution must be 480p, 720p or 1080p` | Resolution is not one of the three tiers |
| `invalid_duration` | `duration must be -1 or between 2 and 45 seconds` | Duration out of range |
| `invalid_reference_task_type` | `reference_task_type must be auto, reference, edit or extend` | Invalid route type |
| `task_not_exist` | `task_not_exist` | The queried task does not exist |
| `resolution_price_not_configured` | `resolution price is not configured` | That resolution tier has no price configured (site configuration issue; contact tokenra.io) |

When a task is submitted successfully but generation fails upstream, the query API returns `status: FAILURE`; `fail_reason` is the reason given by the upstream.

## Billing rules

- The `happywan` model is billed per second. **Per-second unit price = the live price table for each resolution**, converted on the fly by the `price` command from `/api/pricing` (`video_resolution_prices` and `model_ratio`; 480p, 720p, 1080p — matching the tokenra.io pricing page).
- Output seconds are billed by the finished video's duration; routes with input video (reference videos, editing, extension) also add the input video seconds, at the same price as output. Images and audio are free. The audio switch is the same price.
- A pre-charge is taken at submission: pre-charged seconds = output duration (`auto` counts as the 45-second cap) + 45 seconds (when there is input video, or on the edit/extend routes). If the pre-charge is not available, the request is rejected immediately with 403 insufficient balance and nothing is submitted.
- After completion, billing is settled on actual seconds: settled seconds = `input_video_duration + output_video_duration`, refunding any excess and charging any shortfall. When the upstream reports no usage, the pre-charge is kept.
- A failed submission produces no video, and the pre-charged amount is refunded.

Always use the output of `python scripts/happywan.py price` as the live price; after a price change the script needs no update.
