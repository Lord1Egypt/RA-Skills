# REST API

Base URL `https://api.json2video.com/v2`. Every request sends the key in the `x-api-key` header. Read the key
from the `JSON2VIDEO_API_KEY` environment variable; never print it, log it, or put it in a movie JSON. For a
third-party tool, suggest a separate key with the `render` role, so it can be revoked on its own.

Full reference: https://json2video.com/docs/v2/reference/api-endpoints · OpenAPI:
https://json2video.com/docs/v2/openapi.json

## Render a movie

```bash
curl -s -X POST https://api.json2video.com/v2/movies \
  -H "x-api-key: $JSON2VIDEO_API_KEY" \
  -H "Content-Type: application/json" \
  -d @movie.json
```

```json
{ "success": true, "project": "UXIi8nnvnYi7vBh4", "timestamp": "2026-12-08T17:52:10.000Z" }
```

Render a saved template instead of a full movie:

```json
{ "template": "YOUR_TEMPLATE_ID", "variables": { "headline": "Hello" } }
```

`POST /v2/movies` is not idempotent: each call creates a new render. Do not resend after a timeout without
checking first (list recent renders, or use the MCP `render_video` `client_request_id`).

## Wait for the result

```bash
curl -s "https://api.json2video.com/v2/movies?project=UXIi8nnvnYi7vBh4&format=simple" \
  -H "x-api-key: $JSON2VIDEO_API_KEY"
```

```json
{
  "success": true,
  "movie": {
    "status": "done",
    "message": "",
    "project": "UXIi8nnvnYi7vBh4",
    "url": "https://…/renders/2026-12-08-….mp4",
    "thumbnail": "https://…/renders/2026-12-08-….jpg",
    "ass": "https://…/renders/2026-12-08-….ass",
    "duration": 7.4,
    "width": 1080,
    "height": 1920
  },
  "remaining_quota": { "time": 1807 }
}
```

- `status`: `pending` → `running` → `done` or `error`. On `error`, `message` names the failing property.
- Poll every 5–10 seconds, never faster. Most short videos finish in under a minute; long ones take minutes.
- `remaining_quota.time` is the credit balance in seconds of video.
- `ass` is the subtitle file, if the movie had subtitles. You can edit it and pass it back as `captions`.
- Without `project`, the same endpoint lists recent renders (`from`, `to`, `limit`, `next_token`).

A minimal shell loop:

```bash
P=UXIi8nnvnYi7vBh4
while :; do
  S=$(curl -s "https://api.json2video.com/v2/movies?project=$P&format=simple" -H "x-api-key: $JSON2VIDEO_API_KEY")
  case "$S" in *'"status":"done"'*|*'"status":"error"'*) echo "$S"; break;; esac
  sleep 8
done
```

## Make a reel (one call, no movie JSON)

```bash
curl -s -X POST https://api.json2video.com/v2/reels \
  -H "x-api-key: $JSON2VIDEO_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{ "type": "photo", "idea": "Three habits that help you fall asleep faster",
        "format": "vertical", "length": 30, "client_request_id": "sleep-habits-1" }'
```

The answer comes at once with `reel.id` (`r_…`) and `status: "running"`. Then:

- `GET /v2/reels/{id}` every 5–10 seconds (30 for a motion reel) until `status` is `done` or `error`, or set
  `"webhook": "https://…"` in the request. A photo reel takes about a minute and a half.
- The video is in `reel.video.url` (and `download_url`). The links are valid for an hour: get the reel again for
  new ones. The reel and its files are kept 30 days.
- `"dry_run": true` answers the price and the estimated length without running or charging anything. Call it
  first and tell the user the price.
- `client_request_id`: the same id within 24 hours returns the same reel and charges nothing again.
- `"until": "script"` stops after the script, for free. `PATCH /v2/reels/{id}` changes lines,
  `POST /v2/reels/{id}/revise` asks for another script in words (`{ "feedback": "Make it funnier" }`), and
  `POST /v2/reels/{id}/continue` with `{ "until": "export" }` makes the rest and charges then.
- `GET /v2/reels/options` lists the languages, voices, styles, music tracks and subtitle styles.

Reel errors worth knowing: `402 insufficient_credits` (the answer says the balance), `403 paid_only` (a motion
reel from a free account), `422 script_too_long` (over 90 s, or over 60 s on a free account), `429
too_many_reels` or `daily_limit` (wait; `next_at` says when). Full reference:
https://json2video.com/docs/v2/reference/api-endpoints/reels-create.md

## Errors that matter (movies)

| Response | Meaning | What to do |
|---|---|---|
| `400` | The JSON is invalid (message says where) | Fix and validate; do not retry as is |
| `401` not enough credits / quota | Balance or plan limit reached | Final. Tell the user to add credits |
| `401` movie larger than plan allowance | Resolution above the plan (free: 1080p) | Lower the resolution or upgrade |
| `403` `account_suspended` | Balance reached zero | Final until credits are added |
| `404` `Template not found` | Wrong template ID, or another account's | Check the ID with `GET /v2/templates` |
| `413` `movie_json_too_large` | Body over 2 MB | Shorter media URLs, or split the video |
| `500` | Temporary server error | Retry with backoff |
| render `status: error`, "longer than your plan allowance" | Free plan: 60 s per video | Shorten or upgrade |

## Deliver the file (exports)

All destinations go in one `exports` object:

```json
"exports": [
  { "destinations": [
      { "type": "webhook", "endpoint": "https://example.com/hook" },
      { "id": "my-saved-sftp-connection" }
  ] }
]
```

- **Webhook:** a `POST` once per render, success or failure, with a flat JSON body: `success`, `project`,
  `url`, `thumbnail`, `duration`, `width`, `height`, `client-data` (and `error` on failure). Answer with a 2xx within 30 seconds, ignore payloads with `"test": true`, and de-duplicate on
  `project` (a 5xx answer is retried).
- **Amazon S3:** only through a destination saved in Dashboard → Connections:
  `{ "type": "aws-s3", "id": "<connection id>" }`. Never put AWS keys in the movie (the API refuses it).
- **FTP/SFTP and email:** see https://json2video.com/docs/v2/guides/production.
- Delivery results are in `movie.destinations_result` of the status call.

Rendered files are deleted 7 days after the render. `DELETE /v2/movies?project=<id>` deletes one sooner.

## Templates and media

| Call | Does |
|---|---|
| `GET /v2/templates` | List templates; `?id=<id>` for one; `&format=jsonschema` for its variables as a JSON Schema |
| `POST /v2/templates` | Create (`{ "name", "movie" }`) or update (`?id=<id>`) a template. Needs a key with the `editor` role or higher |
| `DELETE /v2/templates?id=<id>` | Delete a template |
| `GET /v2/media` | List the media library (files with stable URLs, kept while the account has credits) |
| `POST /v2/media/file` | Get a presigned URL to upload a file (up to 500 MB), then `PUT` the bytes |

## SDKs and CLI

- Node.js: `npm install @json2video/json2video-sdk` · PHP: Composer `json2video/json2video-php-sdk`
  (https://json2video.com/docs/v2/reference/sdks)
- CLI: `npm install -g @json2video/cli`, then `json2video --help`. It also runs the local MCP server.
