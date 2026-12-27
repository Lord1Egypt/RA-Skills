---
name: zebracat-translate
description: |
  Translate and dub a finished video into one or more languages, with optional captions: the
  speech is re-voiced in the target language and the visuals stay. A glossary keeps brand and
  product names as written.
  Use when the user says "translate this video to Spanish", "dub this into Japanese", "make
  this in French and German", "I need this in 10 languages", "subtitle and dub", "make a
  multilingual version", or "add captions in Arabic", and a source video exists.
  Not for: a new video in another language (zebracat-video, with the script in that language),
  captions on a video in its own language (zebracat-repurpose), voice cloning (zebracat-voice),
  text-only translation.
allowed-tools: Bash, WebFetch, Read, Write, mcp__zebracat__*, mcp__plugin_zebracat_zebracat__*, mcp__claude_ai_Zebracat__*
metadata:
  version: "1.4.2"
  homepage: https://zebracat.ai
  argument-hint: "[video_url] [--to language]"
  openclaw:
    requires:
      env: [ZEBRACAT_API_KEY]
    primaryEnv: ZEBRACAT_API_KEY
---

# Zebracat Video Translation 🦓

Localize a finished video into one or more languages. You provide a source video URL and target language(s); the engine handles transcription, translation, re-voicing, and (optionally) captions, then re-renders. This is **not** new-video generation — the source's visuals and performance are preserved.

## Skill Announcement

> 🦓 **Using: zebracat-translate** — translating your video

## Files & Paths

| Operation | Path | Purpose |
|-----------|------|---------|
| Write | `zebracat-video-log.jsonl` | Append one JSON line per finished translation |
| Temp write | `/tmp/zebracat/` | Downloaded source / result MP4s, deleted after the session |

## What leaves the user's machine

The source video is sent to Zebracat to be transcribed, re-voiced and rendered; say so when you ask for
it. A public link the user gave can be used as it is. A local file, or a video behind a login, is
uploaded only after the user says yes to sending that file.

## UX Rules

1. **Be concise.** No translation IDs or status JSON in chat — report "Spanish version ready: <link>".
2. **No internal jargon.** Don't say "polling", "task_id", "endpoint". Say "translating", "almost done".
3. **Polling is silent.** Background long jobs; surface only on per-language completion, hard failure, or a single >5-min note.
4. **One result, one message.** Deliver each language as it finishes with a one-line summary.
5. **Never narrate transport choice.** MCP vs CLI vs REST is internal.
6. **Reply in the user's language.** Detect from their first message; keep technical language names canonical.

## Transport Detection (pick one silently)

Same ladder as the suite — full version: https://github.com/zebracatai/skills/blob/main/CLAUDE.md

1. **CLI (API key)** — `ZEBRACAT_API_KEY` set + CLI works.
2. **REST (API key)** — key set, no CLI.
3. **MCP (OAuth)** — no key + the Zebracat MCP tools are available (a tool named `create_video` from the Zebracat server, under any prefix). **Preferred for end users.**
4. **CLI (signed in)** — no env key, no MCP, `zebracat auth status` exits 0 (signed in with `zebracat login`).
5. **Neither** → tell the user once how to connect MCP or the CLI.

> **Hard rule:** `ZEBRACAT_API_KEY` set ⇒ CLI/REST. Unset ⇒ MCP OAuth.

## Try this first

> Translate https://example.com/promo.mp4 into Spanish with captions.

You get back the price first; the Spanish video comes after the user's yes.

## Workflow

Four phases. Phase 1 is the only place you ask questions. Phases 2–3 are silent, except for the upload question and the price. Phase 4 is one short message per language.

```
Phase 1 — Discover     gather source video + target language(s)
Phase 2 — Pre-flight   validate language, check source reachability, set flags (silent, asks before any upload)
Phase 3 — Submit+Poll  kick off, background poll, surface only on done/fail
Phase 4 — Deliver      post each result with a one-line summary
```

### Phase 1 — Discover

Ask only what you don't already have. One or two questions per turn.

**Required:**
1. **Source video.** A public URL (or a Zebracat task_id / output from a prior step). If missing: *"What's the source video — a public link?"*
2. **Target language(s).** Ask open-ended: *"Which language(s) should I translate it into?"* Accept one or many; validate in Phase 2.

**Important (smart defaults, ask only if relevant):**
3. **Captions.** Default ON for talking-head/corporate. Mention it if you flip the default.
4. **Render now?** `should_render` / `--render` — default to rendering the final dubbed video; offer a draft if the user wants to review first.

📖 **Language list, regional variants, RTL + locale gotchas → [references/languages.md](references/languages.md)**

### Phase 2 — Pre-flight (silent, except before an upload)

- **Validate the language** against the supported list: `list_translate_languages()` (MCP), `zebracat language list --translate` (CLI), `GET /video/translate/languages` (REST). Send the ISO 639-1 code ("Spanish" → `es`, "Chinese" → `zh`, "Brazilian Portuguese" → `pt`). If the language is not in the list, say so and offer the closest ones.
- **Check the source is reachable.** A public HTTPS URL returning a video works directly. A 404 or an HTML page → ask for another link. A local file, or a video behind a login → stop and ask: *"This video isn't public. Can I upload it to Zebracat to translate it?"* Only on a yes: a one-time upload link (`create_upload_link` / `POST /uploads/link`), then use the final URL it gives. Never work around a login.
- **Brand and product names:** if the video says names that must not be translated, use a glossary:
  `list_glossaries()`, or `create_glossary(name, terms)`; change one with `update_glossary`, remove one
  with `delete_glossary` (only when the user asks, after their yes). Pass its id as `glossary_id` (REST `/glossaries`, same field). Free.
- **No regional variants.** The API takes the language only (`es`, not Spain vs Mexico): if the user asks for a region, say so before submitting.

### Phase 3 — Submit + Poll (silent)

Submit one job per target language.

**MCP:**
```
translate_video(
  video_url="https://…/source.mp4",
  target_language="es",
  enable_caption=true,
  should_render=true,
  glossary_id=<optional>
)
```
Without `confirmed` it answers the price and makes nothing: show it, and on the user's yes call it
again with `confirmed=true`.

**CLI:**
```bash
zebracat video translate --url "https://…/source.mp4" --to es --render --wait
```
For multiple languages, submit one job each and capture every `task_id`. `--wait` blocks per job; for batches, drop `--wait` and poll each.

**Poll** (background): `get_video(task_id)` / `zebracat video get <id>`. Cadence: 30s for the first 3 min, then 60s. Most finish in a few minutes; long sources take longer. Deliver each language as it completes — don't wait for all.

### Phase 4 — Deliver

One message per completed language:

> ✅ Spanish — <video_url> · captions on

Append a line to `zebracat-video-log.jsonl` per finished translation (`video_type:"translation"`, `topic:"<source> → <lang>"`). If a language fails, give one short line with the likely cause (unreachable source URL, unsupported language, or insufficient credits) and move on.

## Source Quality

Translation can't improve on the source. If the source has muffled audio, heavy background music, or very low resolution, the dub inherits it. Warn the user **upfront** in Phase 2 — not after a weak result. For a first-time user or a long video, suggest testing one language first before batching many.

## Cost & time awareness

The price is what `translate_video` answers before `confirmed`; each language is its own translation. The CLI and REST have no quote step and start at once, so get the user's yes first. For batches, say the count: *"That's 5 languages — want me to do all five?"* Check `get_balance()` / `zebracat account usage` if credits look low; a 402 carries a `topup_url` (API key) or `upgrade_url` (plan): show it.

## Best Practices

1. **Validate the language string** before submitting.
2. **Check the language is supported** before promising it (`list_translate_languages`).
3. **Source quality is the ceiling** — say it upfront.
4. **Suggest a test language** for new users or long videos.
5. **Deliver per-language** as each finishes.
6. **Never narrate transport.**
