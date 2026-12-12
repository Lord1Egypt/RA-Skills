---
name: silence-removal-audio-cleanup
description: "Remove silences, dead air, pauses, and filler words (um, uh) on word boundaries, clean audio noise, generate AI voiceovers and TTS, add background music and sound effects (SFX), and auto-duck music under speech (-18 LUFS)."
version: 1.0.12
author: levea_ai
license: MIT
---

# Silence Removal and Audio Cleanup

Remove dead air, pauses, and filler words from video and audio timelines with automatic music ducking.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=silence-removal-audio-cleanup
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`; set `LEVEA_ENABLE_AUTONOMOUS=1` on the local stdio server to also list `autonomous_edit`).
  4. Describe the edit you want in plain language; the tool returns a project ID and, after export, an MP4 URL.

## When to use

- Removing silent pauses and dead air from spoken-word recordings.
- Trimming filler words and tightening conversational pacing.
- Balancing dialogue loudness and ducking background music under speech.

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
  "prompt": "Remove silences longer than 0.5 seconds, cut filler words, and normalize dialogue audio to -14 LUFS.",
  "project_id": "project_example_01"
}
```

## Capabilities

- Silence and pause detection with frame-accurate timeline trimming.
- Filler-word removal and breath attenuation.
- Licensed library music fitted to the video length, sound effects on cuts, and sidechain ducking under dialogue.
- Broadcast loudness normalization and vocal clarity EQ.

## Response fields

- `success` (boolean): True when the edit and verification passed.
- `status` (string): One of `completed`, `waiting`, `awaiting_input`, or `failed`.
- `projectId` (string): Active project identifier for subsequent edits.
- `projectRevision` (number): Committed project revision number.
- `videoUrl` (string, optional): Rendered MP4 download URL when export completes.
- `verificationReport` (object): `status` is `verified`, `rejected`, `unverified`, or `not_applicable`, with each failed check and what repair tried.
- `qualityNotes` (array, optional): Advisory notes about the result.
- `jobId` (string, optional): Async render job identifier for status polling via `check_job_status`.
