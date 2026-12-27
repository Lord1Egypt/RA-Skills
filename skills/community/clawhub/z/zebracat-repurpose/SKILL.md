---
name: zebracat-repurpose
description: |
  Rework a video or audio the user already has with Zebracat's media tools: cut a long video
  (podcast, webinar, interview, YouTube video) into short captioned clips, burn captions in,
  turn it vertical or square following the speaker, transcribe it, cut the ums and long pauses,
  score how likely it is to go viral, open it on a reaction hook, make it sharper (1080p or 4K),
  or remove its background.
  Use when the user says "cut my podcast into shorts", "turn this webinar into clips", "add
  captions to my video", "make this vertical", "reframe for TikTok", "transcribe this", "give
  me the text of this video", "remove the ums", "clean up the pauses", "will this go viral", "a
  reaction video for my app demo", "upscale this to 4K", "remove the background".
  Not for: a new video from an idea (zebracat-video), dubbing into another language
  (zebracat-translate), a new face in a clip (zebracat-swap), one new image, clip or sound
  (zebracat-media), videos on a schedule (zebracat-workflows).
allowed-tools: Bash, WebFetch, Read, Write, mcp__zebracat__*, mcp__plugin_zebracat_zebracat__*, mcp__claude_ai_Zebracat__*
metadata:
  version: "1.4.2"
  homepage: https://zebracat.ai
  argument-hint: "[video link and what to do with it]"
  openclaw:
    requires:
      env: [ZEBRACAT_API_KEY]
    primaryEnv: ZEBRACAT_API_KEY
---

# Zebracat Repurpose 🦓

Take a video or audio the user already has and make more of it: clips, captions, a vertical cut,
a transcript, a cleaner take, a score, a sharper or cut-out copy. Nothing new is invented: the
user's own picture and sound are reworked. Every tool answers a `media_id`, read back with
`get_media`; the results land in the user's Zebracat library.

**Docs for agents:** https://api.zebracat.ai/docs/guides/media-tools.md · API base
`https://api.zebracat.ai/api/v1/public/`

## Try this first

> Cut this podcast into 5 vertical clips of under a minute: https://www.youtube.com/watch?v=...

You get back the price of the clips (a link's price is known once it is fetched) and, on the
user's yes, each clip's title, hook line and link.

## Skill Announcement

> 🦓 **Using: zebracat-repurpose** — reworking your video

## Files & Paths

| Operation | Path | Purpose |
|-----------|------|---------|
| Read | files the user points to | Brought in with an upload link first |
| Write | transcript files (optional) | `transcript.txt` / `.srt` the user asked to save |
| Temp write | `/tmp/zebracat/` | Downloaded results, deleted after the session |

## Hard rules

1. **Price first.** A paid tool is sent unconfirmed first (MCP: no `confirmed`; REST:
   `"dry_run": true`): it answers the exact price and spends nothing. Show it, ask, then send the
   same call with `confirmed=true` (REST without `dry_run`). Never type a price from memory.
2. **Free tools have a daily limit.** Captions, reframe, transcribe and reaction videos are free
   on every plan up to a number a day and a video length; REST `dry_run` shows both. Past it:
   `429 daily_limit`. On the free plan their result carries the Zebracat watermark: say so.
3. **Only the user's own files.** Every tool takes a video in the user's library, one of their
   Zebracat videos, or (for clips) a public link. Other URLs are refused (`not_in_library`).
4. **One at a time.** The free tools run one job at a time per user (`429 one_at_a_time`): wait
   for the job before starting the next.
5. **Concise.** No ids or payloads in chat. Show links when done.

## Transport Detection (pick one silently)

Full ladder: https://github.com/zebracatai/skills/blob/main/CLAUDE.md

1. **REST (API key)**: `ZEBRACAT_API_KEY` set. Send
   the REST calls below with the key (`X-API-KEY` header). An API key pays dollars on any plan.
2. **MCP (OAuth, preferred)**: no key and the Zebracat MCP tools are available (a tool named
   `create_video` from the Zebracat server, under any prefix). Spends the plan's AI credits.
3. **Neither**: tell the user once how to connect MCP (`https://mcp.zebracat.ai/mcp`) or make a
   key at https://studio.zebracat.ai/developers.

## The tools

| Job | MCP | REST (`/api/v1/public`) | Price |
|---|---|---|---|
| Long video → short captioned clips | `create_clips(url or upload_id, count, max_seconds, aspect_ratio)` | `POST /videos/clips` | paid, quote first |
| Burn captions in | `add_captions(upload_id or url or task_id, language, style, position)` | `POST /media/captions` | free, daily limit |
| Vertical 9:16 or square 1:1 | `reframe_video(task_id or upload_id or url, aspect_ratio)` | `POST /media/reframe` | free, daily limit |
| The words as text and .srt | `transcribe_media(upload_id or url or task_id, language)` | `POST /media/transcribe` | free, daily limit |
| Cut the ums and long pauses | `remove_filler_words(upload_id or url or task_id, pauses)` | `POST /media/remove-fillers` | paid, quote first |
| How likely it is to go viral | `score_virality(task_id or url or upload_id)` | `POST /virality` | paid, quote first |
| The score of a video made on Zebracat | — | `GET /videos/{task_id}/virality` | free |
| A reaction hook, then the user's video | `list_reactions()` → `create_reaction_video(recipe_id, hook_line, person_id, upload_id)` | `GET /media/reactions` → `POST /media/reaction` | free, daily limit |
| Sharper: 1080p or 4K | no MCP tool | `POST /media/upscale` | paid, quote first |
| Remove the background | no MCP tool | `POST /media/remove-background` | paid, quote first |
| Read the job and the file | `get_media(media_id, wait_s)` | `GET /media/{media_id}` | free |

Paid tools need a paid plan with MCP (OAuth): a free plan gets `402 upgrade_required`; show the
`upgrade_url`. An API key pays dollars on any plan. Upscale and background removal are REST only:
on MCP, say they need an API key or the dashboard.

📖 **Fields, choices and example bodies → [references/tools.md](references/tools.md)**

## Flow

### 1 — What does the user have, and what do they want?

- **The video:** a public link (YouTube, TikTok, Instagram…: `create_clips` only), a file on
  their computer (step 2), a file already uploaded (`list_uploads()`, REST `GET /uploads`), or a
  video they made on Zebracat (`list_videos()`: its `task_id`).
- **The job:** map their words to one row above. Several jobs in a row are fine (cut into clips,
  then score each); do them one at a time.

### 2 — Bring a file in

`create_upload_link(use="translate", filename)` (REST `POST /uploads/link`) answers an
`upload_url` to give the user (a page where they pick the file) and the `url` the file will have.
Once they uploaded it, send that `url` to the tool. `POST /uploads` itself takes pictures only.

### 3 — Quote, ask, run

1. Paid tool: send it unconfirmed (MCP) or with `"dry_run": true` (REST). Show the price in one
   line. A link's clip quote has no price until the link is fetched: say the price follows.
2. Free tool: say it is free within the daily limit (and the watermark on the free plan).
3. On the user's yes, send the call (`confirmed=true` for a paid MCP tool; REST with an
   `Idempotency-Key` header). It answers a `media_id`.

### 4 — Wait and deliver

`get_media(media_id, wait_s=45)` waits in one call (REST `GET /media/{media_id}?wait_s=30`);
ask again after `poll_after_s`, silently, until `done` or `failed` (nothing charged).

| Tool | What to show when `done` |
|---|---|
| clips | each of `result.clips[]`: `title`, `hook_line`, `video_url`. Each clip is a normal Zebracat video: it can be edited, posted (zebracat-video) or scored |
| captions | `url` and the `.srt` (`srt_url`) |
| reframe | `url`; `follow` says whether it followed the speaker or the largest face |
| transcribe | `text` (or save it with `txt_url` / `srt_url`) |
| fillers | `url`, how many words were cut and the seconds before and after; `nothing_cut` means the file was already clean |
| virality | `score` (0-100), the 3 `reasons`, the 3 `fixes`, `best_hook_second` |
| reaction, upscale, background | `url` |

## Errors

| Answer | Action |
|--------|--------|
| `429 daily_limit` | Today's free uses are spent: say when to try again, or suggest the dashboard. |
| `429 one_at_a_time` | Wait for the running job, then send this one. |
| `not_in_library` | Bring the file in with an upload link (step 2). |
| `no_speech` | The video has no speech to caption, transcribe or clean. |
| `400 too_long` / over `max_seconds` | The video is too long for this tool: say the limit. |
| `409 already_sharp` | Upscale: the file is already at that size. |
| `409 reaction_not_made` | That reaction was not made for that character: pick another from `list_reactions`. |
| `402 upgrade_required` | A paid tool on a free plan: show the `upgrade_url`. |
| `402` short of credits or dollars | Show `required` vs `available` and the `topup_url` or `upgrade_url` the 402 carries. |
| `404` on virality | Scoring is not open to this account yet, or the video has no score (`not_scored`). |

## Hand-offs

- A new video from an idea → **zebracat-video**. The clips posted → **zebracat-video** (posting).
- Another language with dubbed voices → **zebracat-translate**. A new face → **zebracat-swap**.
- A new image, clip, track or sound → **zebracat-media**.
