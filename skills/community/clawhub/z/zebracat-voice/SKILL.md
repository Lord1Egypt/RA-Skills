---
name: zebracat-voice
description: |
  Browse, preview and pick a Zebracat voice, clone the user's voice from a sample, or design a
  new voice from a description, and settle the tone. Returns a voice_id for zebracat-video and
  zebracat-avatar.
  Use when the user says "what voices are available", "preview voices", "pick a voice for my
  video", "clone my voice", "use my own voice", "make a voice from this recording", "design a
  voice", "I want a calm / energetic / deep voice", "choose a tone", or a voice is needed before
  a video.
  Not for: making the video (zebracat-video), setting up a person on camera (zebracat-avatar),
  dubbing a video into another language (zebracat-translate).
allowed-tools: Bash, WebFetch, Read, Write, mcp__zebracat__*, mcp__plugin_zebracat_zebracat__*, mcp__claude_ai_Zebracat__*
metadata:
  version: "1.4.2"
  homepage: https://zebracat.ai
  argument-hint: "[tone or 'clone']"
  openclaw:
    requires:
      env: [ZEBRACAT_API_KEY]
    primaryEnv: ZEBRACAT_API_KEY
---

# Zebracat Voice 🦓

Find the right voice for a video: browse and preview Zebracat's voice library, pick a tone, or clone the user's own voice from a sample. The output is a `voice_id` that zebracat-video and zebracat-avatar consume.

## Skill Announcement

> 🦓 **Using: zebracat-voice** — finding your voice

## Files & Paths

| Operation | Path | Purpose |
|-----------|------|---------|
| Read/Write | `AVATAR-<NAME>.md` | Save a chosen/cloned `voice_id` into a character (optional) |
| Temp write | `/tmp/zebracat/` | Voice preview audio + the clone sample, deleted after the session |
| Remote upload | Zebracat (clone) | The user's voice sample, uploaded only when they provide it |

## UX Rules

1. **Be concise.** No voice IDs or payloads in chat — describe the voices ("a warm, calm female voice").
2. **No internal jargon / no transport narration.**
3. **Preview before choosing.** Play 2–3 candidates; never auto-pick.
4. **Stop at the choice.** Wait for the user to pick.
5. **Cloning needs explicit consent + a real sample** — never clone without the user actively providing their own voice and confirming it's theirs to use.

## Language Awareness

Detect the user's language; reply in it. When listing voices, filter by the target **video language** so candidates actually speak it. Tone words map to natural language; keep `voice_id` values as-is.

## Transport Detection (pick one silently)

Same ladder as the suite — full version: https://github.com/zebracatai/skills/blob/main/CLAUDE.md

1. **CLI (API key)** → 2. **REST (API key)** → 3. **MCP (OAuth, preferred)**: no key and the Zebracat MCP tools are available (a tool named `create_video` from the Zebracat server, under any prefix) → 4. **CLI (saved API key)** → 5. tell the user how to connect.

> **Hard rule:** `ZEBRACAT_API_KEY` set ⇒ CLI/REST. Unset ⇒ MCP OAuth.

## Try this first

> Find me a calm, warm female voice in English for a meditation video.

You get back two or three voices with previews to listen to. Browsing and previews are free.

## Workflow

### Phase 0 — Browse, clone or design?

- **Browse / pick** (default) → Phase 1.
- **Clone** ("use my own voice", "clone this recording") → Phase 2.
- **Design** ("a warm, deep narrator in his fifties", no recording) → Phase 2b.

### Phase 1 — Browse & preview

List voices, filtered to the target language and (if stated) gender/tone:

**MCP:** `list_voices(language=<lang>, gender=<optional>)`; the user's own: `list_cloned_voices()`
**CLI:** `zebracat voice list --search <words> --limit 20 --human`
**REST:** `GET /voices?limit=20&search=<words>&language=<lang>` (without `limit` it answers the whole catalog)

1. Read the desired tone from the user (or infer from the video brief).
2. Narrow to 2–3 strong candidates that match tone + language.
3. **Preview each** — download the preview audio to `/tmp/zebracat/` and play it inline (or share the preview URLs).
4. ⛔ **STOP.** Wait for the user to pick. Don't auto-select.

Default to Zebracat's voices. Only auto-suggest a cloned/premium voice if the user asked for it.

📖 **Tone vocabulary, gender/age/energy filters, language matching → [references/tones.md](references/tones.md)**

### Phase 2 — Clone a voice

Clone the user's own voice from a sample.

1. **Consent + sample.** Ask the user to provide a clean recording of **their own** voice and confirm they have the right to use it. A good sample is 30–60s, clear, single speaker, minimal background noise.
2. **Submit the clone:**

**MCP:** `clone_voice(…)`: the sample as a URL (a local file: `create_upload_link` first); it asks for `confirmed`.
**CLI:** `zebracat voice clone` — pass the sample file; follow `zebracat voice clone --help` for the exact flags.
**REST:** `POST /voice/clone`. Rename or delete a clone: `zebracat voice delete`, `delete_cloned_voice` (MCP, with `confirmed`), `/voice/clone/{voice_id}`.

3. **Confirm + preview** the cloned voice, then treat it like any other `voice_id`.

📖 **Sample requirements, quality tips, consent, troubleshooting → [references/voice-cloning.md](references/voice-cloning.md)**

### Phase 2b — Design a voice from a description

For a voice nobody has recorded. API key only (REST or `zebracat voice design`): no MCP tool yet; in MCP mode
say so and offer the catalog or a clone.

1. **Design:** `POST /voices/design {"description", "sample_text"?, "language"?}` (`"dry_run": true`
   first: it answers the price, 1 AI credit per design) → `202 {media_id}`.
2. **Listen:** `GET /media/{media_id}` until `status` is done; `result.candidates[].audio_url` are three
   candidates. Play them; the user picks one.
3. **Save:** `POST /voices/design/{media_id}/save {"candidate_id", "name"}` → a `voice_id` (it uses one
   of the plan's voice slots; `409 voice_limit_reached` when they are full).

### Phase 3 — Pick tone

Tone shapes delivery (pace, warmth, energy). Confirm the tone alongside the voice — e.g. "calm and reassuring", "energetic and upbeat", "authoritative". Write the tone into the video brief in plain words (there is no separate mood field) so the delivery matches. Some voices read better in some tones; preview before committing.

### Phase 4 — Hand off

Return the `voice_id` (and tone). Then offer:
- *"Want to make a video with this voice?"* → **zebracat-video** (`voice_id=<id>`).
- *"Want to give it to a character?"* → **zebracat-avatar** (save into `AVATAR-<NAME>.md`).

If the user is mid-way through a video and just needed a voice, hand the `voice_id` straight back to zebracat-video.

## Best Practices

- **Preview, never assume.** Two voices that read similar on paper sound very different.
- **Match the language first**, then tone — a perfect tone in the wrong language is useless.
- **Clone responsibly.** Own-voice + consent + a clean sample. Decline if the sample isn't the user's own voice.
- **Tone follows content.** Calm for wellness/education, high-energy for ads/social, authoritative for finance/B2B.
- **Default to Zebracat's voices.** Use the standard voices unless the user explicitly wants their own.
