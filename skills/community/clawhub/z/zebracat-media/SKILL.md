---
name: zebracat-media
description: |
  Make one thing with Zebracat's media tools, with no video plan: one AI image, one short AI
  clip on the model the user picks, an original music track, a sound effect, a photo of a person
  that speaks a script, or a video of a person made to say new words. Each answers its price
  first, then makes the file into the user's library.
  Use when the user says "make me an image", "make a thumbnail", "draw a picture of X", "a
  5-second clip of X", "make a jingle", "make background music", "a whoosh sound effect", "make
  this photo say ...", "make my photo speak", "make him say something else in this clip", or
  asks which image or clip models they can use.
  Not for: a whole video with scenes from an idea (zebracat-video), a video the user already has
  to cut, caption, reframe or transcribe (zebracat-repurpose), dubbing into another language
  (zebracat-translate), a person or character to reuse in videos (zebracat-avatar), videos on a
  schedule (zebracat-workflows).
allowed-tools: Bash, WebFetch, Read, Write, mcp__zebracat__*, mcp__plugin_zebracat_zebracat__*, mcp__claude_ai_Zebracat__*
metadata:
  version: "1.4.2"
  homepage: https://zebracat.ai
  argument-hint: "[what to make]"
  openclaw:
    requires:
      env: [ZEBRACAT_API_KEY]
    primaryEnv: ZEBRACAT_API_KEY
---

# Zebracat Media 🦓

Make one picture, one clip, one track or one sound from the user's words, on the model they pick,
without planning a whole video. Every tool answers a `media_id`; the file lands in the user's
Zebracat library and is read back with `get_media`.

**Docs for agents:** https://api.zebracat.ai/docs/guides/media-tools.md · API base
`https://api.zebracat.ai/api/v1/public/`

## Try this first

> Make me a square image of a sunlit kitchen at 6 am with steam rising from a coffee cup.

You get back the price of the image (from the quote) and, on the user's yes, the picture's link.

## Skill Announcement

> 🦓 **Using: zebracat-media** — making your image, clip or sound

## Files & Paths

| Operation | Path | Purpose |
|-----------|------|---------|
| Read | files the user points to | Brought in with an upload link first |
| Temp write | `/tmp/zebracat/` | Downloaded results, deleted after the session |

## Hard rules

1. **Price first, every time.** Send the call unconfirmed (MCP: no `confirmed`; REST:
   `"dry_run": true`). It answers the exact price and spends nothing. Show it, ask, then send the
   same call with `confirmed=true` (REST: without `dry_run`). Never type a price from memory.
2. **Models from the list.** `list_media_models()` names the models this user's plan may use,
   with their prices, `seconds` range and how many reference images they read. Pick from it;
   never guess a model name.
3. **A face needs consent.** `create_avatar_video` and `lipsync_video` need `consent: true`: ask
   the user whether the person shown is them or gave permission. Never assume it.
4. **One retry key.** Send an `idempotency_key` (REST: `Idempotency-Key` header). A retry with the
   same key answers the same job, never a second charge.
5. **Concise.** No ids or payloads in chat. Show the file's link when it is done.

## Transport Detection (pick one silently)

Full ladder: https://github.com/zebracatai/skills/blob/main/CLAUDE.md

1. **REST (API key)**: `ZEBRACAT_API_KEY` set. Send the REST
   calls below with the key (`X-API-KEY` header). An API key pays the same credits in dollars
   (the quote's `usd`).
2. **MCP (OAuth, preferred)**: no key and the Zebracat MCP tools are available (a tool named
   `create_video` from the Zebracat server, under any prefix). Spends the plan's AI credits.
3. **Neither**: tell the user once how to connect MCP (`https://mcp.zebracat.ai/mcp`) or make a
   key at https://studio.zebracat.ai/developers.

## The tools

| Make | MCP | REST (`/api/v1/public`) |
|---|---|---|
| The models and their prices | `list_media_models()` | `GET /media/models` |
| One image | `generate_image(prompt, model, aspect_ratio, refs)` | `POST /images/generate` |
| One short clip | `generate_clip(prompt, model, seconds, aspect_ratio, refs)` | `POST /clips/generate` |
| A music track | `generate_music(description, seconds, instrumental)` | `POST /audio/music` |
| A sound effect | `generate_sound_effect(description, seconds)` | `POST /audio/sound-effects` |
| A photo of a person that speaks | `create_avatar_video(image_url or upload_id, script, voice_id, consent)` | `POST /avatars/talk` |
| A video of a person saying new words | `lipsync_video(task_id or upload_id or url, script, voice_id, consent)` | `POST /media/lipsync` |
| Read the job and the file | `get_media(media_id, wait_s)` | `GET /media/{media_id}` |

Who may use what:

- Images: every plan has an image model; better ones on paid plans (`list_media_models`).
- Clips, music, sound effects, speaking photos and new words: paid plans. An API key pays dollars
  on any plan. An OAuth login on a free plan gets `402 upgrade_required`: show the `upgrade_url`.

## Flow

### 1 — What does the user want?

Map their words to one row above. "A thumbnail" is an image (`aspect_ratio` `16:9` for YouTube,
`9:16` for a vertical cover). "A jingle", "background music", "a beat" is music. "A whoosh", "a
door slam", "applause" is a sound effect. "Make this photo say…" is a speaking photo. "Make him
say something else in this clip" is new words.

If they want a whole video with scenes, a voice-over and captions, hand off to **zebracat-video**.

### 2 — Bring files in (only when the user has one)

- References for an image or clip (`refs`) are URLs of images in the user's Zebracat library: an
  earlier image's `result.url`, or an upload.
- A file on the user's computer: `create_upload_link(use, filename)` (REST `POST /uploads/link`)
  answers an `upload_url` to give the user and the `url` the file will have. `use: "picture"`
  for a photo, `"translate"` for a video. After they uploaded it, send that `url`.
- Already uploaded: `list_uploads()` (REST `GET /uploads`) lists their files with ids.

### 3 — Write the prompt

- **Image or clip:** describe what is seen: subject, place, light, framing, and for a clip the
  movement ("slow push in", "the wave breaks on the rocks"). One shot per clip.
- **Music:** mood, genre, instruments, tempo ("warm lo-fi beat with soft piano"); `instrumental`
  true for no vocals. Describe the sound, never an artist or a song: those are refused
  (`refused`, nothing charged).
- **Sound effect:** the sound itself and its length ("a heavy wooden door slams, short echo").
- **Speaking photo / new words:** the `script` the person says and a `voice_id` (from
  **zebracat-voice** or `list_voices()`), or an `audio_url` of one speaker with
  `one_speaker: true`. The face stays exactly as in the photo or video.

📖 **Each tool's fields and example bodies → [references/media-tools.md](references/media-tools.md)**

### 4 — Quote, ask, make

1. Send the call unconfirmed. MCP answers `status: awaiting_confirmation` with the quote; REST
   with `dry_run: true` answers `{credits, usd, quote}`.
2. Tell the user in one line: what will be made, on which model, and the price.
3. On their yes, send the same call with `confirmed=true` (REST without `dry_run`, with an
   `Idempotency-Key`). It answers a `media_id`.

### 5 — Wait and deliver

`get_media(media_id, wait_s=45)` waits in one call (REST `GET /media/{media_id}?wait_s=30`).
`status`: `queued`, `running`, `done` (`result.url`, `result.asset_id`) or `failed` (`error`;
nothing charged). Ask again after `poll_after_s` until `done`, silently. Then give the user the
link; the file is also in their Zebracat library and can be used in a video
(`uploads=[{url, kind}]` in **zebracat-video**).

## Errors

| Answer | Action |
|--------|--------|
| `402 upgrade_required` | This tool needs a paid plan: show the `upgrade_url`. |
| `402` short of credits or dollars | Show `required` vs `available` and the `topup_url` or `upgrade_url` the 402 carries. |
| `refused` | The description named an artist or a song, or the safety check said no: say why and offer to rewrite it. Nothing was charged. |
| `consent_required` | Ask the user about the person shown (rule 3). |
| `failed` on `get_media` | Say what `error` says; nothing was charged. Offer one retry with a changed prompt. |
| `api_key_billing_pending` | API-key billing is not on for this server: use the MCP/OAuth path. |

## Hand-offs

- A whole video from an idea, with scenes and a voice → **zebracat-video**.
- A video the user already has: cut into clips, captions, vertical, transcript, fewer ums,
  sharper, no background → **zebracat-repurpose**.
- A new language with dubbed voices → **zebracat-translate**. A voice to reuse →
  **zebracat-voice**.
