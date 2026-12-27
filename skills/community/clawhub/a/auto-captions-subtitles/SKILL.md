---
name: auto-captions-subtitles
description: "Generate word-by-word animated captions, Hormozi captions, karaoke subtitles, SRT/VTT/ASS/SCC/TTML subtitle files, translated subtitles, and lip-synced dubbing (built-in templates, 字幕). Use when adding captions, subtitles, Hormozi/MrBeast styles, keynote/editorial/podcast caption templates, karaoke text, translating video, or dubbing."
version: 1.1.5
author: levea_ai
license: MIT
---

# Auto Captions and Subtitles

Generate synchronized word-by-word animated captions and translated subtitles for video timelines.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Perplexity, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=auto-captions-subtitles
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`).
  4. Call `source_map` with your `video_url`: it creates a project and returns its project ID (pass it as `project_id` on every later call); `EXPORT_VIDEO` returns the MP4 URL.

## When to use

- Generating word-level synchronized captions from a video audio track.
- Styling subtitles with built-in typography presets such as karaoke or pill highlights.
- Translating timeline captions into another language.

## Tool interface

<!-- surface:start name=skill-surface -->
**On the Levea MCP server** (`https://api.livecore.ai/api/v1/misc/mcp`, or `npx -y levea-mcp-server`): your agent plans the edit and the direct tools run it — `search_tools` → `source_map` → `execute_batch` → `render_preview` (look; fix with another `execute_batch`) → `VERIFY_EDIT` → `EXPORT_VIDEO`, with `get_action_schema` for exact params and `search_skills` / `load_skill` for craft playbooks.
`levea-mcp-server` 0.8.15 lists 37 tools, the same on the hosted endpoint and with npx; Levea does not plan edits from a prompt for agents (the old autonomous tools were removed).
<!-- surface:end -->

Plan the edit yourself and drive Levea's direct tools: `search_tools` → `source_map` → `execute_batch` → `render_preview` → `VERIFY_EDIT` → `EXPORT_VIDEO` (the same tools on the MCP server and in the OpenClaw plugin). Call `search_skills` / `load_skill` for this craft's playbook, `get_action_schema` for exact params, then run the planned canonical actions with `execute_batch` and check them with `render_preview`.

### Example tool input

For "Generate word-by-word captions at the bottom of the frame using the viral-pop preset", plan the edit as a canonical action:

```json
{
  "project_id": "project_example_01",
  "actions": [
    { "action": "GENERATE_CAPTIONS", "params": { "style": "viral-pop", "position": "bottom", "max_words_per_chunk": 1 } }
  ]
}
```

(An `execute_batch` call; check each action's params with `get_action_schema`.)

## Capabilities

- Speech-to-text word timing alignment on the active timeline, plus `LyricTranscriber` word-timed line alignment on musical/sung performances.
- **Built-in GPU caption templates** including Hormozi (`hormozi`), Spotlight (`spotlight`), karaoke (`karaoke`), in-place cumulative word reveals (`prism-pro`, `keyword-serif-swap`, `form`, `marigold-fill-caps`, `editorial-left-reveal`), two-tier keynote stacks (`keynote-italic-stack`, `amber-headline-stack`, `red-headline-stack`), condensed B-roll bars (`broll-yellow-bar`), editorial side notes (`left-notes`), and soft cinema subtitles (`analog`, `film-subtitle`).
- Template-locked vertical anchor preservation (`position_y_locked`) and anchor-aware left/right safe-zone math (`anchor_x`) so left-aligned and mid-screen templates keep their authored placement while auto-placed captions dodge faces and lower-third graphics.
- Animated word entrances, smooth Gaussian glow halos, directional bevel rims, and burn-aways; Latin, Devanagari/Hindi, Arabic, Hebrew, CJK, Cyrillic, and Greek text.
- Multi-language subtitle translation and lip-synced dubbing.
- Subtitle files: `EXPORT_SUBTITLES { format }` writes the timeline's captions as `srt`, `vtt`, `ass` (styled, with karaoke word timing), `scc` (broadcast closed captions in CEA-608, 29.97 fps drop-frame, up to four 32-character rows) or `ttml` (IMSC1 Text Profile; `language` sets `xml:lang`), one cue per caption chunk; `remove_fillers: true` leaves out um / uh. A scene without captions fails with `SUBTITLE_EXPORT_NO_CAPTIONS`. `IMPORT_SRT` reads SRT, VTT, TTML and SCC back in.
- The highlight box, underline and strikethrough of an active word follow the word when its letters move (per-letter motion, line or whole-caption grouping), in preview and export. A template's active-word pop can overshoot and settle (`ae-stack-blur`).
- Caption words can be targeted by reference: `@caption_word:<caption group or cue id>#<N | word id>` resolves to the cue layer id, the word's index, its text or its time (`.start`, `.end`, `.mid`), whichever the param takes; `@word:"phrase"#N` names the N-th time a phrase is spoken.
- Readable-speed motion: render preparation slows a keyframed move of readable text that is too fast to read within its read window, keeping its easing.

## Response fields (direct calls)

- `success` (boolean): every step ran (a batch is atomic unless `allow_partial` is set).
- `status` (string): `completed`; `running` (the call outlived the wait and keeps running: follow its `dc_…` `taskId` with `check_task_status`, or resend the identical call, which is never applied twice); or a failure with `failureCode` (`INVALID_PARAMS` lists every bad param before anything runs; `BATCH_STEP_FAILED` names `failedStepIndex`, nothing saved).
- `projectId` (string): the project; pass it as `project_id` on every later call.
- `stepReceipts` (array): one receipt per step, listing `createdLayerIds`.
- `finishingApplied` / `structuralChanges`: what the structural finishing pass (safe zones, timeline reconcile, layout) changed after the steps.
- `jobId` (string, optional): an export still rendering; poll `check_job_status` with `wait: true`.
- `videoUrl` (string, optional): the exported file.

Results are unverified until you look: check them with `render_preview` and `VERIFY_EDIT` before `EXPORT_VIDEO`.
