---
name: auto-captions-subtitles
description: "Generate word-by-word animated captions, Hormozi captions, karaoke subtitles, SRT/VTT transcripts, translated subtitles, and lip-synced dubbing (219 templates, 字幕). Use when adding captions, subtitles, Hormozi/MrBeast styles, keynote/editorial/podcast caption templates, karaoke text, translating video, or dubbing."
version: 1.1.4
author: levea_ai
license: MIT
---

# Auto Captions and Subtitles

Generate synchronized word-by-word animated captions and translated subtitles for video timelines.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=auto-captions-subtitles
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`; set `LEVEA_ENABLE_AUTONOMOUS=1` on the local stdio server to also list `autonomous_edit`).
  4. Describe the edit you want in plain language; the tool returns a project ID and, after export, an MP4 URL.

## When to use

- Generating word-level synchronized captions from a video audio track.
- Styling subtitles with built-in typography presets such as karaoke or pill highlights.
- Translating timeline captions into another language.

## Tool interface

Use the registered `ai-video-editor` (OpenClaw plugin) tool, or call `search_skills` / `load_skill` + `execute_action` / `execute_batch` for direct canonical control (the MCP server's default). On the MCP server, `autonomous_edit` is listed only when its environment sets `LEVEA_ENABLE_AUTONOMOUS=1`.

### Tool parameters

<!-- edit-contract:start (generated from contract/edit-contract.json — edit that file, then run node scripts/sync-contract.mjs) -->
- `prompt` (string, required): Description of the video edit to perform, in the user's own words.
- `project_id` (string, optional): Project identifier returned by a prior call; reuse it for every follow-up edit on the same video.
- `video_url` (string, optional): Public source video URL when starting a new project.
- `assets` (array, optional): Input media (video, image, audio) as public HTTP/HTTPS URLs.
- `scene` (object, optional): Existing scene/timeline state to continue editing (advanced).
- `captionTemplatePreset` (string, optional): Caption template id to apply: a builtin slug (e.g. `hormozi`, `viral-pop`, `karaoke`) or a saved template id. With the MCP server, `list_caption_templates` lists the exact ids; elsewhere, name the look in the prompt.
- `captionTemplateMode` (string, optional): How to apply `captionTemplatePreset`: one of `add`, `recreate`, `style`, `translate`, `clear`, `remove_fillers`.
- `workingMemory` (object, optional): `workingMemory` from an earlier edit result on this project; send it back unchanged to continue from that turn.
- `attachedImages` (array, optional): Reference image URLs for planning (style, branding).
- `style_reference_url` (string, optional): A reference video whose editing style the result should match (pacing, captions, framing, zooms, transitions, grade).
- `skills` (array, optional): Your own saved skills (save_skill) to apply to this edit, as "user/<slug>" ids. Skills saved with apply: always are applied to every edit without being named.
- `flaggedIssues` (array, optional): Specific problems the user flagged that this run must fix.
- `brandId` (string, optional): Brand kit to apply to this call.
- `projectBrandId` (string, optional): Default brand kit for the project; persists across calls.
- `core_only` (boolean, optional): Return only rendering-essential scene fields (smaller responses).
<!-- edit-contract:end -->

### Example tool input

```json
{
  "prompt": "Generate word-by-word captions at the bottom of the frame using the viral-pop preset.",
  "project_id": "project_example_01"
}
```

## Capabilities

- Speech-to-text word timing alignment on the active timeline, plus `LyricTranscriber` word-timed line alignment on musical/sung performances.
- **219 built-in GPU caption templates** including Hormozi (`hormozi`), Spotlight (`spotlight`), karaoke (`karaoke`), in-place cumulative word reveals (`prism-pro`, `keyword-serif-swap`, `form`, `marigold-fill-caps`, `editorial-left-reveal`), two-tier keynote stacks (`keynote-italic-stack`, `amber-headline-stack`, `red-headline-stack`), condensed B-roll bars (`broll-yellow-bar`), editorial side notes (`left-notes`), and soft cinema subtitles (`analog`, `film-subtitle`).
- Template-locked vertical anchor preservation (`position_y_locked`) and anchor-aware left/right safe-zone math (`anchor_x`) so left-aligned and mid-screen templates keep their authored placement while auto-placed captions dodge faces and lower-third graphics.
- Animated word entrances, smooth Gaussian glow halos, directional bevel rims, and burn-aways; Latin, Devanagari/Hindi, Arabic, Hebrew, CJK, Cyrillic, and Greek text.
- Multi-language subtitle translation and lip-synced dubbing.

## Response fields

- `success` (boolean): True when the edit and verification passed.
- `status` (string): One of `completed`, `waiting`, `awaiting_input`, or `failed`.
- `projectId` (string): Active project identifier for subsequent edits.
- `projectRevision` (number): Committed project revision number.
- `videoUrl` (string, optional): Rendered MP4 download URL when export completes.
- `verificationReport` (object): `status` is `verified`, `rejected`, `unverified`, or `not_applicable`, with each failed check and what repair tried.
- `qualityNotes` (array, optional): Advisory notes about the result.
- `jobId` (string, optional): Async render job identifier for status polling via `check_job_status`.
