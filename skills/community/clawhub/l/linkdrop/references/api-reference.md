# Linkdrop API & Platform Reference

Detailed payloads, media limits, platform formats/settings, and error codes for the Linkdrop MCP server (`https://linkdrop.bio/mcp`) and REST API v1 (`https://linkdrop.bio/api/v1`).

---

## Posts

### Example Request

```json
POST /api/v1/schedule/posts
{
  "id": "3f0c1f5e-6c1f-4a53-9d0b-2f7f3c0e9a11",
  "caption": "Our winter guide is here.",
  "profileIds": ["<instagram-account-id>", "<linkedin-account-id>"],
  "mediaIds": ["<media-id>"],
  "timing": "later",
  "scheduledAt": "2026-12-24T09:00",
  "targets": {
    "<instagram-account-id>": {
      "caption": "Our winter guide is here. Comment GUIDE and we'll send it to you.",
      "flowId": "<flow-id>",
      "settings": { "firstComment": "What are you making first?" }
    }
  }
}
```

- Responses return `post`, `timeZone`, and optional `warnings`. Later, call `schedule_get_post`: `results` shows per-account URLs or failure reasons, and `unsureOn` lists accounts where an earlier attempt may have published without confirmation.
- Maximum **20 media files** and **10,000 characters** (subject to lower per-platform limits).
- On `PATCH /schedule/posts/:id`, send only fields that change. `targets` merges account by account; `null` clears one field or clears all overrides for an account (`targets[profileId]: null`).
- `status` is `"draft"`, `"scheduled"`, `"publishing"`, `"published"`, or `"failed"`. Retry a failed post with `timing: "now"` or a new `scheduledAt`.
- `schedule_get_analytics` covers 7 to 90 `days`. Unavailable metrics return `null`, never `0`.

### Media Files & Multipart Upload

Supported types: **JPEG, PNG, WebP, GIF, MP4, MOV** (use MP4 for LinkedIn and Bluesky).

- `sourceUrl` (public `https` URL): images up to **30 MB**, videos up to **50 MB**.
- `base64`: up to **10 MB**.
- Larger files (up to **128 MB**):
  1. `POST /schedule/media/upload-url` with `name`, `contentType`, and `bytes`.
  2. `PUT` each chunk of `partBytes` to its presigned URL in `uploadUrls` within 1 hour.
  3. `PUT /schedule/media/upload-url` with `mediaId` to finalize.

### Per-Platform Formats & Settings (`targets[profileId]`)

- **Instagram:** format `"post"` (1–20 images and videos together, not 1 video alone; caption ≤ 2200) | `"reel"` (1 video; caption ≤ 2200) | `"story"` (1 image or 1 video; no caption).
  - Settings: `firstComment` (text ≤ 2200; post & reel), `collaborators` (text ≤ 100; post & reel), `tags` (text ≤ 700; post & reel), `grid` (`true`|`false`, default `true`; reel while `trial` is `false`), `trial` (`true`|`false`, default `false`; reel), `graduation` (`"manual"`|`"performance"`, default `"manual"`; reel while `trial` is `true`), `aiLabel` (`true`|`false`, default `false`; post & reel).
  - User tag coordinates on an Instagram `"post"`: each username in `settings.tags` also needs `tagPlaces: { "<mediaId>": [{ "name": "maya", "x": 0.4, "y": 0.6 }] }` (`x`, `y` from `0` to `1`; a video takes `name` alone; `"reel"` only needs `settings.tags`).
- **Facebook:** format `"post"` (1–10 images, 1 video, or text alone; caption ≤ 10000) | `"reel"` (1 video; caption ≤ 10000).
  - Settings: `firstComment` (text ≤ 2200).
- **TikTok:** format `"video"` (1 video; caption ≤ 2200) | `"photos"` (1–20 images; caption ≤ 4000).
  - Settings: `title` (text ≤ 90; photos), `draft` (`true`|`false`, default `false`), `privacy` (`"everyone"`|`"followers"`|`"friends"`|`"self"`; required while `draft` is `false`), `comments` (`true`|`false`, default `false`; while `draft` is `false`), `duet` (`true`|`false`, default `false`; video while `draft` is `false`), `stitch` (`true`|`false`, default `false`; video while `draft` is `false`), `disclosure` (`"none"`|`"own"`|`"branded"`|`"both"`, default `"none"`; while `draft` is `false`), `aiLabel` (`true`|`false`, default `false`; while `draft` is `false`), `music` (`true`|`false`, default `false`; photos while `draft` is `false`).
- **YouTube:** format `"short"` (1 video; caption ≤ 5000) | `"video"` (1 video; caption ≤ 5000; YouTube classifies based on file).
  - Settings: `title` (text ≤ 100; required), `visibility` (`"public"`|`"unlisted"`|`"private"`, default `"public"`), `kids` (`true`|`false`, default `false`), `tags` (text ≤ 500), `category` (`"people"`|`"travel"`|`"entertainment"`|`"education"`|`"howto"`|`"sports"`|`"music"`|`"pets"`|`"science"`, default `"people"`), `altered` (`true`|`false`, default `false`), `notify` (`true`|`false`, default `true`).
- **LinkedIn:** format `"post"` (1–20 images, 1 video, or text alone; caption ≤ 3000).
  - Settings: `firstComment` (text ≤ 2200).
- **Threads:** format `"post"` (1–20 images and videos together, or text alone; caption ≤ 500).
  - Settings: `firstComment` (text ≤ 500), `topic` (text ≤ 50), `replies` (`"everyone"`|`"followers"`|`"following"`|`"mentioned"`, default `"everyone"`).
- **X:** format `"post"` (1–4 images, 1 video, or text alone; caption ≤ 280).
  - Settings: `firstComment` (text ≤ 280), `replies` (`"everyone"`|`"following"`|`"verified"`|`"subscribers"`|`"mentioned"`, default `"everyone"`), `aiLabel` (`true`|`false`, default `false`), `partnership` (`true`|`false`, default `false`).
- **Pinterest:** format `"pin"` (1 image; caption ≤ 800) | `"carousel"` (2–5 images; caption ≤ 800) | `"video"` (1 video; caption ≤ 800).
  - Settings: `board` (board ID from `schedule_list_accounts`; required), `title` (text ≤ 100), `link` (text ≤ 2048).
- **Bluesky:** format `"post"` (1–4 images, 1 video, or text alone; caption ≤ 300).
  - Settings: `firstComment` (text ≤ 300), `replies` (`"everyone"`|`"following"`|`"followers"`|`"mentioned"`|`"nobody"`, default `"everyone"`), `quotes` (`true`|`false`, default `true`), `linkCard` (`true`|`false`, default `true`), `language` (`"none"` or ISO 639-1 code such as `"en"`, `"fr"`, `"de"`, `"es"`, etc.; default `"none"`), `warning` (`"none"`|`"sexual"`|`"nudity"`|`"porn"`|`"graphic"`, default `"none"`).

---

## Flows

### Quick Flow Request

```json
POST /api/v1/flows/quick
{
  "id": "9b1f7d1c-1b0e-4a53-8a8e-0f6b2f1f7c22",
  "name": "Winter guide",
  "connectionId": "<from /flows/connections>",
  "triggerKind": "comment_keyword",
  "keyword": "GUIDE",
  "post": "next_post",
  "collectEmail": true,
  "emailPrompt": "Where should we send it? Reply with your email.",
  "deliveryText": "Here you go!",
  "linkTitle": "Open the guide",
  "linkUrl": "https://example.com/guide"
}
```

- Goes live immediately unless `publish: false`. If it cannot publish (missing plan or unverified email), it saves as a draft with `publishWarning`.
- Custom flows use `POST /api/v1/flows` with `name`, `connectionId`, and `definition` (`trigger`, `participation`, `entryNodeId`, `nodes`), matching the `document` returned by `flows_get`.
- Message length is counted in **bytes** on Instagram and **characters** on Facebook Messenger (`flows_get_schema` provides exact limits).

---

## Pages

### Component Update Request

```json
PATCH /api/v1/pages/:id/components/:componentId
{
  "content": {
    "items": [
      {
        "id": "<its-own-id>",
        "title": "Winter guide",
        "url": "https://example.com/guide"
      }
    ]
  },
  "expectedDraftVersion": 12,
  "publish": false
}
```

- `content` and `style_overrides` merge into existing fields; set `mergeContent: false` to replace `content` completely.
- Add a component with `type`, `variant`, `content`, and optional `index`.

---

## Query Parameters for List Endpoints

- `GET /schedule/media`: `limit`, `cursor`
- `GET /schedule/posts`: `status`, `order`, `limit`, `cursor`
- `DELETE /schedule/posts/:id`: `recordOnly`
- `GET /schedule/analytics`: `days`, `detail`
- `GET /schedule/best-times`: `profileIds`
- `GET /flows/schema`: `channel`
- `GET /flows/examples`: `id`, `category`, `feature`, `channel`, `full`
- `GET /flows/posts`: `connectionId`, `kind`, `cursor`
- `GET /flows/contacts`: `search`, `tag`, `email`, `attention`, `state`, `flowId`, `connectionId`, `includeCatalog`, `cursorId`, `cursorAt`
- `GET /flows/contacts/:id`: `cursorId`, `cursorAt`
- `GET /flows/analytics`: `days`, `flowId`
- `GET /pages/components`: `type`, `variant`
- `DELETE /pages/:id/components/:componentId`: `publish`, `expectedDraftVersion`
- `GET /pages/:id/analytics`: `range`

---

## Error Codes

REST returns `{ "error": { "code", "message", "details"? } }`. MCP returns `isError: true` with `{ "error": "<code>", "message", "details"? }`.

| Code | HTTP | What to do |
| --- | --- | --- |
| `unauthorized` | 401 | Key or OAuth session expired/revoked; request a new one. |
| `insufficient_scope` | 403 | Key lacks permission, or workspace doesn't have that product. |
| `plan_required` | 402 | Workspace plan doesn't cover the action; tell the user. |
| `email_not_verified` | 403 | User must confirm their email address first. |
| `invalid_input` | 400 | Field value is wrong; check `details` for allowed values. |
| `invalid_post_settings` | 400 | Platform won't accept the post as configured; check `details`. |
| `missing_scheduled_at` | 400 | `timing: "later"` requires `scheduledAt`. |
| `time_zone_needed` | 400 | Workspace has no timezone; add an explicit offset to `scheduledAt`. |
| `invalid_flow_definition` | 422 | Flow cannot run; check `details.issues` hints. |
| `missing_version` | 400 | Send `versionId` and `revision` from `flows_get` with `definition`. |
| `flow_changed` | 409 | Flow changed concurrently; re-read and reapply. |
| `conflict` | 409 | Page changed concurrently; re-read and reapply. |
| `id_taken` | 409 | `id` belongs to a different record; generate a new UUID. |
| `media_uploading` | 409 | File isn't finalized in library yet; complete the upload. |
| `post_conflict` | 409 | Post state prevents that change; check `message`. |
| `may_have_published` | 409 | May already be live on accounts in `details`; verify before `confirmResend: true`. |
| `already_published` | 409 | Post is live and deleting won't take it down; use `recordOnly: true` for Linkdrop's record only. |
| `sample_content` | 400 | Placeholder text would publish; replace every path in `details.paths`. |
| `rate_limited` | 429 | Wait `Retry-After` seconds, then retry. |
