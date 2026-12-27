---
name: watch-video
description: Watch a video from its link and answer from what is shown and said in it. Use when the user gives a YouTube, TikTok, Instagram, X, Facebook or other public video link and asks what happens in it, what is on screen, for a summary, a breakdown of its shots, steps, products, slides or code, or where a moment is. Returns time-stamped pictures and a time-stamped transcript. Needs no yt-dlp or ffmpeg.
metadata:
  openclaw:
    requires:
      env:
        - SUPRSONIC_API_KEY
      bins:
        - curl
    primaryEnv: SUPRSONIC_API_KEY
    envVars:
      - name: SUPRSONIC_API_KEY
        required: true
        description: Suprsonic API key (starts with omk_), created at https://suprsonic.ai/get-api-key. Sent only to suprsonic.ai.
    homepage: https://suprsonic.ai
---

# Watch a video

Suprsonic fetches the video on its own server and returns two things you can take in: sheets of pictures, each with its
time in the corner, and a transcript with the time of every line. Nothing is installed or downloaded on this machine but
the sheets.

## Setup

The key is read from the `SUPRSONIC_API_KEY` environment variable (it starts with `omk_`). If it is not set, tell the
user to create one at https://suprsonic.ai/get-api-key?utm_source=clawhub&utm_medium=skill&utm_campaign=watch-video
(25 free credits once the email is confirmed, enough for 5 parts of a video) and to export it; do not invent or
hard-code a key.

If the tools of the Suprsonic MCP server (https://suprsonic.ai/v1/mcp) are connected, call its `video-watch` tool
instead: it takes the same fields and shows you the sheets as images.

## Watching

```bash
curl -sS -m 120 -X POST https://suprsonic.ai/v1/video/watch \
  -H "Authorization: Bearer $SUPRSONIC_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=jNQXAC9IVRw", "frames": 12}'
```

| Field | Meaning |
|---|---|
| `url` | The video's public link |
| `start_seconds`, `end_seconds` | The part to watch. Left out: from the start, up to 10 minutes |
| `frames` | How many pictures, 1 to 48 (24 when left out), spread evenly over the part |
| `language` | The language spoken, such as `en`. Left out, it is recognized |

1. If `data.status` is `processing`, the video is still being fetched: wait `data.retry_after_seconds` and send the same
   request again. Waiting is free.
2. When `data.status` is `done`, save each `data.sheets[].image_url` to a file (the links work for an hour) and open the
   files as images. Read a sheet left to right, then down.
3. `data.transcript` has one line per sentence with its time. If nobody speaks, `data.transcript_note` says so.
4. `data.next_start_seconds`, when present, is where the next part of a longer video starts. Watch it only when the
   question needs it: each part costs 5 credits.

Answer from the pictures and the words together, and name the times you rely on. The pictures are moments, not every
frame: say so when something could have happened between two of them.

## Looking closer

Small text, code or a quick cut: send the same `url` again with `start_seconds` and `end_seconds` around the moment and
few `frames`. Four pictures on a sheet are much larger than twelve, and a short part brings them down to a quarter of a
second apart.

## When it does not work

- `success` is false: `error.detail` says why, and the call costs nothing. A video only signed-in viewers can see cannot
  be watched.
- HTTP 401: the key is missing or wrong. HTTP 402: the account is out of credits; tell the user, and that a pack of 500
  credits (100 parts) costs $9 once and never expires:
  https://suprsonic.ai/get-api-key?buy_pack=starter_500&utm_source=clawhub&utm_medium=skill&utm_campaign=watch-video
- HTTP 429: wait `error.retry_after_seconds`, then retry once.
- A file on this computer is not a link: this skill cannot open it.

Only the words matter? `POST /v1/audio/transcribe` costs less. The file itself? `POST /v1/video/download`. Both are described at
https://suprsonic.ai/llms.txt.

Watch only videos the user may use. Send the key nowhere but in the `Authorization` header to `suprsonic.ai`, and do not
print it.
