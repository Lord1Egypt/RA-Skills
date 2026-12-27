---
name: zebracat-avatar
description: |
  Set up a person or character to reuse in Zebracat AI videos, from the user's photo, a saved
  character or a ready-made person, with a voice, saved to an AVATAR-NAME.md file. zebracat-video then
  casts them in AI videos, speaking with lip-sync. Also makes new looks (outfit, place) of them.
  Use when the user says "set up an avatar", "give my videos a face", "I want a spokesperson",
  "create a character called X", "design a character named Y", "use my photo as the person in
  my videos", "put my character in a new outfit", or wants a person ready before a video. For a
  character AND a video in one request, run this first, then zebracat-video.
  Not for: making the video (zebracat-video), cloning a voice (zebracat-voice), a new face in an
  existing clip (zebracat-swap), translating (zebracat-translate).
allowed-tools: Bash, WebFetch, Read, Write, mcp__zebracat__*, mcp__plugin_zebracat_zebracat__*, mcp__claude_ai_Zebracat__*
metadata:
  version: "1.4.2"
  homepage: https://zebracat.ai
  argument-hint: "[name or description]"
  openclaw:
    requires:
      env: [ZEBRACAT_API_KEY]
    primaryEnv: ZEBRACAT_API_KEY
---

# Zebracat Characters 🦓

Set up a person or character the user wants in their videos, and keep them the same from video to
video. They appear in AI videos like any actor: zebracat-video casts them from their picture, and
they speak with lip-sync in the chosen voice. This skill picks the person, pairs a voice, optionally
makes new looks (outfit, place), and saves it all to `AVATAR-<NAME>.md`.

There is no separate avatar format: never send `media_type: avatar`. A character goes into a
normal video as an upload, `uploads: [{url: <picture URL>, kind: "person"}]`.

## Skill Announcement

> 🦓 **Using: zebracat-avatar** — setting up your character

## Try this first

> Set up a character called Maya from this photo, with a warm female voice: <photo link>

You get back Maya's picture and two or three voices to choose from, then a saved character file
that zebracat-video uses. Picking and saving are free.

## Files & Paths

| Operation | Path | Purpose |
|-----------|------|---------|
| Read | `AVATAR-<NAME>.md` | Load an existing character to reuse or update |
| Write | `AVATAR-<NAME>.md` | Save the character (Appearance / Voice / Zebracat ids) |
| Temp write | `/tmp/zebracat/` | Voice previews, deleted after the session |

Pictures are uploaded to Zebracat only when the user gives them (a photo of themselves, a mascot).
Before the upload, say that the photo is sent to Zebracat, which stores it to make the character, and
wait for a yes. For a photo of someone else, ask first whether that person agreed.

## UX Rules

1. **Be concise.** No ids or raw payloads in chat: "Maya is ready", not the plumbing.
2. **No internal jargon.** Never name phases or transports to the user.
3. **One or two questions at a time.** Walk the phases in order; don't batch a form.
4. **Read workspace files before asking.** Check `AVATAR-*.md` first; only ask for what's missing.
5. **Stop at checkpoints.** Wait for approval before saving and before picking a voice.
6. **Keep the person as they are.** Never ask for a "better" version of the user's photo.

## Language Awareness

Detect the user's language; reply in it. When pairing a voice, filter by the video language so the
voices speak it. Ids and enum values stay in English.

## Transport Detection (pick one silently)

Same ladder as the rest of the suite — full version: https://github.com/zebracatai/skills/blob/main/CLAUDE.md

1. **CLI (API key)** — `ZEBRACAT_API_KEY` set + CLI works.
2. **REST (API key)** — key set, no CLI.
3. **MCP (OAuth)** — no key + the Zebracat MCP tools are available (a tool named `create_video` from the Zebracat server, under any prefix). **Preferred for end users.**
4. **CLI (signed in)** — no env key, no MCP, `zebracat auth status` exits 0 (signed in with `zebracat login`).
5. **Neither** → tell the user once how to connect MCP or the CLI.

> **Hard rule:** `ZEBRACAT_API_KEY` set ⇒ CLI/REST. Unset ⇒ MCP OAuth.

## AVATAR File Convention

One file per character: `AVATAR-<NAME>.md` at the workspace root.

```markdown
# Character: <Name>

## Appearance
- Who: <natural language: age, look, wardrobe>
- Picture: <URL of the picture Zebracat casts>

## Voice
- Tone / accent / energy: <natural language>

## Zebracat
- Avatar ID: <id from list_avatars or a photo avatar, if any>
- Character ID: <id from list_characters, if any>
- Look ID: <the look it is filmed in, if any>
- Voice ID: <paired voice id>
- Voice Name: <human-readable>
- Last Synced: <ISO timestamp>
```

zebracat-video reads `Picture` (cast as an upload of kind `person`) and `Voice ID` from this file.

## Workflow

### Phase 0 — Who are we setting up?

1. **Reuse / update** — an `AVATAR-<NAME>.md` exists. Read it: "You already have <Name>. Reuse, change the look, or start fresh?"
2. **Named character** — "create a character called Cleo" → use the given name.
3. **The user or their brand's face** (default) — "give my videos a face" → ask for a name if it is not obvious.

### Phase 1 — Where the person comes from

| Source | MCP | CLI | REST (`/api/v1/public`) |
|---|---|---|---|
| **The user's photo** (themselves, a mascot) | `create_avatar_from_image` (a local file: `create_upload_link` first) | `zebracat avatar clone` | `POST /avatars/clone` |
| **A saved character** (Library) | `list_characters()`, `create_character(…)`, `update_character(id, …)` | `zebracat character list` / `create` | `/characters`, `/characters/{id}` |
| **A ready-made person** | `list_avatars()` | `zebracat avatar list --human` | `GET /avatars` |

Show pictures, never just names: 3–5 options for a ready-made person. A photo avatar is made in the
background: confirm it is ready before saving.

**Deleting a saved character** happens only when the user asks for it. Name the character, say it is
removed from their Zebracat library, and wait for an explicit yes. Only after that yes:
`delete_character(id, confirmed=true)` / `zebracat character delete`. Never delete as part of a setup, an update or "start over".

📖 **Picking a person, photo guidance, saved characters → [references/avatar-selection.md](references/avatar-selection.md)**

⛔ **STOP.** Show the chosen person (picture + one line) and wait for approval.

### Phase 2 — New looks (optional)

The same person in another outfit or place ("put Maya in a navy suit on a rooftop"), for an avatar
the user owns:

- **List:** `list_avatar_looks(avatar_id)` / `GET /avatars/{avatar_id}/looks`.
- **Make:** `create_avatar_look(avatar_id, description, count)` without `confirmed` answers the price
  (2 credits per look, paid plans); on the user's yes, the same call with `confirmed=true`
  (REST `POST /avatars/{avatar_id}/looks`, `"dry_run": true` first). Read the job with `get_media(media_id)`:
  `result.looks` are the new pictures. A look whose face changed is refused and not charged.
- **Film in it:** `set_avatar_look(avatar_id, look_id)` / `POST /avatars/{avatar_id}/looks/current` (free);
  `look_id: null` goes back to the person's own photos. Save the look's picture as `Picture`.

### Phase 3 — Pair a voice

**MCP:** `list_voices(language=<lang>, gender=<optional>)` · **CLI:** `zebracat voice list --human`

Default to Zebracat's voices. Present 2–3 with previews. For the user's **own** voice, hand off to
**zebracat-voice** to clone one, then come back with the `voice_id`.

⛔ **STOP.** Wait for the user to pick. Don't auto-select.

### Phase 4 — Save

Write `AVATAR-<NAME>.md` (Appearance, Voice, Zebracat ids, timestamp). Say it is saved and that
zebracat-video will use it.

### Phase 5 — Make a video (optional)

Hand off to **zebracat-video** with the picture and the `Voice ID`: it casts the character in an AI
video as `uploads: [{url: <Picture>, kind: "person"}]` with `voice_id`. Offer a short first video.

## Iteration

- **"Different look"** → Phase 2 (or back to Phase 1 for another person), keep the name and voice.
- **"Different voice"** → Phase 3.
- **"Start over"** → a new character; overwrite the Zebracat section.

The AVATAR file is the source of truth; every change updates it.

## Error Handling

- No match in the catalog → widen the filter, or use the user's photo.
- Photo upload fails → ask for the photo as a local file (`create_upload_link`) or a link, and get
  a yes again if it is a different photo.
- `402` → show the `topup_url` (API key) or `upgrade_url` (plan) the answer carries.
- Stale ids in an AVATAR file → re-list and refresh the file.

📖 **Error → action → [references/troubleshooting.md](references/troubleshooting.md)**
