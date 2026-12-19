# API requests for what the CLI has no command for

`ampost post` sets every post field, platform options included (`-o`, `--options-file`, `-t`). Some
endpoints have no CLI command yet (the platform rules, the queue, an account's board). Call them, or
send a whole post as JSON, with Node, which the skill already needs, and the same `AMPOST_API_KEY`.

## The request

Save this as `ampost-request.mjs` once (it reads the key from the environment and prints the
response):

```js
// Usage: node ampost-request.mjs METHOD PATH [BODY_FILE] [IDEMPOTENCY_KEY]
import { readFileSync } from "node:fs";

const [method, path, bodyFile, idempotencyKey] = process.argv.slice(2);
const headers = { Authorization: `Bearer ${process.env.AMPOST_API_KEY}` };
if (bodyFile) headers["Content-Type"] = "application/json";
if (idempotencyKey) headers["Idempotency-Key"] = idempotencyKey;

const response = await fetch(`https://api.ampost.io${path}`, {
  method,
  headers,
  body: bodyFile ? readFileSync(bodyFile, "utf8") : undefined,
});
console.log(await response.text());
if (!response.ok) process.exitCode = 1;
```

Then:

```sh
node ampost-request.mjs GET /api/platforms                                   # every platform's rules
node ampost-request.mjs POST /api/posts/validate post.json                   # check, create nothing
node ampost-request.mjs POST /api/posts post.json 6f1c2b7e-3d4a-4b5c-8e9f-0a1b2c3d4e5f   # create
```

- Write the body with your file tool, not by pasting it into the shell.
- An error is `{ "error": { "code", "message", "details", "report" } }`; show `message` as it is.
  When `error.report` is present, offer the user to report it with `feedback_submit` (CLI/REST:
  `POST /api/feedback`), including the request and its `X-Request-Id`.
- Use a new UUID as the idempotency key for each new post, and the same one only to retry a create
  that timed out.

## Platform rules

`GET /api/platforms` returns each platform's rules. Note, for the platforms the post goes to:

- `availability`: leave out `coming_soon` platforms (LinkedIn) and say so;
- `text.maxLength`, `link.supported`, `firstComment.supported`, `thread.supported` and
  `thread.maxItems`;
- `media`: `required`, `types`, `maxItems`, size and duration limits;
- `options`: the JSON Schema of `options.<platform>`, with the options a platform requires. Ask the
  user for required values; never pick them for the user.

## The post body

- `targets`: `[{ "platforms": [...] }]` for the default platform set, or with `platformSetId` for
  another set (`ampost platform-sets list --json`).
- `text`, and `options.<platform>.text` where one platform needs a shorter or different version.
- `media`: `[{ "url": "https://...", "type": "image" | "video", "altText": "..." }]` for public https
  URLs. Upload only the files the user chose for this post. For such a file in your workspace,
  `POST /api/media/uploads/direct` with `{ "fileName": "clip.mp4" }` and PUT the file to its
  `uploadUrl` with the given headers; the user does not have to open an upload page. For a file only on
  the user's device, `POST /api/media/uploads` and give the user `uploadPageUrl`. Then
  `GET /api/media/uploads/<id>` every 3-5 seconds until `status` is `completed`, and put its `files`
  into `media` unchanged.
- `linkUrl`, `options.<platform>.firstComment`, `options.<platform>.thread` (`[{ "text": "..." }]`):
  only where the platform supports them, and not a first comment and a thread on one platform.
- When: `"publishNow": true`, `"scheduledFor": "2026-12-01T09:00:00+01:00"`, `"useQueue": true` (one
  target only), or none of them for a draft.

A video as a YouTube Short and an Instagram Reel, with a shorter text on Bluesky. Body of `POST /api/posts/validate`, the same as the `posts_validate` arguments:

```json
{
  "targets": [{ "platforms": ["youtube", "instagram", "bluesky"] }],
  "text": "Three keyboard shortcuts that save me an hour a week #productivity",
  "media": [{ "url": "https://example.com/clips/shortcuts.mp4", "type": "video" }],
  "options": {
    "youtube": { "title": "3 keyboard shortcuts that save an hour a week", "madeForKids": false, "privacyStatus": "public" },
    "instagram": { "placement": "reel", "shareToFeed": true },
    "bluesky": { "text": "3 shortcuts, 1 hour back every week" }
  },
  "publishNow": true
}
```

The validation result lists `errors` and `targets[].errors` per platform. Fix them and validate
again; `warnings` and `mediaConversion` (what Ampost will convert) do not block the post. Then send
the same body to `POST /api/posts` with an idempotency key.
