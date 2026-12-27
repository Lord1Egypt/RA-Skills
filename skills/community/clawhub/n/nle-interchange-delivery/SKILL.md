---
name: nle-interchange-delivery
description: "Hand a Levea edit to another editor or delivery chain: FCPXML (Final Cut Pro, DaVinci Resolve), Premiere Pro XML, OpenTimelineIO and CMX3600 EDL project files, SRT / VTT / ASS / SCC / TTML subtitle files, Lottie animations, ProRes / OpenEXR / alpha masters, broadcast-safe legal levels, camera-log input transforms and burned-in SMPTE timecode."
version: 1.0.0
author: levea_ai
license: MIT
---

# NLE Interchange, Subtitle Files and Finishing Delivery

Export a Levea timeline as a project file another NLE opens, write caption files for broadcast and streaming, import project files and subtitles back, and deliver masters for finishing and compositing.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Perplexity, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=nle-interchange-delivery
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`).
  4. Call `source_map` with your `video_url`: it creates a project and returns its project ID (pass it as `project_id` on every later call); `EXPORT_VIDEO` returns the MP4 URL.

## When to use

- Moving a rough cut built with an agent into Final Cut Pro, DaVinci Resolve, Premiere Pro, Avid or any OpenTimelineIO tool for finishing, grading or conform.
- Bringing a cut from another NLE into Levea (FCPXML, Premiere XML, OTIO, EDL).
- Delivering caption files: SRT / VTT for the web, styled ASS, SCC (CEA-608) for broadcast, TTML (IMSC1) for streaming platforms.
- Delivering masters: ProRes for finishing, ProRes 4444 / VP9 WebM / PNG / OpenEXR with alpha for compositing, broadcast-legal levels for a QC'd delivery, a timecode window (BITC) for review copies.
- Handing vector motion graphics to web and app developers as Lottie.

## Tool interface

<!-- surface:start name=skill-surface -->
**On the Levea MCP server** (`https://api.livecore.ai/api/v1/misc/mcp`, or `npx -y levea-mcp-server`): your agent plans the edit and the direct tools run it — `search_tools` → `source_map` → `execute_batch` → `render_preview` (look; fix with another `execute_batch`) → `VERIFY_EDIT` → `EXPORT_VIDEO`, with `get_action_schema` for exact params and `search_skills` / `load_skill` for craft playbooks.
`levea-mcp-server` 0.8.15 lists 37 tools, the same on the hosted endpoint and with npx; Levea does not plan edits from a prompt for agents (the old autonomous tools were removed).
<!-- surface:end -->

Plan the edit yourself and drive Levea's direct tools: `search_tools` → `source_map` → `execute_batch` → `render_preview` → `VERIFY_EDIT` → `EXPORT_VIDEO` (the same tools on the MCP server and in the OpenClaw plugin). Call `search_skills` / `load_skill` for this craft's playbook, `get_action_schema` for exact params, then run the planned canonical actions with `execute_batch` and check them with `render_preview`.

### Example tool input

```json
{
  "project_id": "project_example_01",
  "actions": [
    { "action": "ADD_MARKER", "params": { "time": 12.0, "label": "Act 2" } },
    { "action": "EXPORT_INTERCHANGE", "params": { "format": "fcpxml", "name": "rough_cut_v2" } },
    { "action": "EXPORT_SUBTITLES", "params": { "format": "ttml", "language": "en-US" } }
  ]
}
```

(An `execute_batch` call; check each action's params with `get_action_schema`.)

## Capabilities

- **NLE project files** — `EXPORT_INTERCHANGE { format, name }`:
  - `fcpxml`: FCPXML 1.10 for Final Cut Pro and DaVinci Resolve. The main picture track is the primary storyline, other clips are connected on a lane per stacking level, audio on lanes below; exact rational times at the timeline rate, drop-frame timecode at 29.97 / 59.94, constant speed, volume / mute / scale / rotation / opacity, dissolves, markers and chapter markers, text as Basic Title.
  - `premiere_xml`: Premiere Pro xmeml (tracks, NTSC timebase, Time Remap, dissolves and dips, titles, sequence markers).
  - `otio`: OpenTimelineIO JSON (one track per overlap level, gaps, speed, dissolves, markers).
  - `edl`: CMX3600 (drop-frame timecode, `D` dissolves, `M2` speed, `* LOC` markers).
  - `aaf` is refused with `AAF_ADAPTER_UNAVAILABLE` unless an AAF adapter is configured on the server.
  - The result is `outputs.export_url` plus `outputs.loss_report`, which lists every clip, effect and marker as exact, approximated, render-and-replace or not representable. Effects, grades and generated graphics that the target cannot express appear there; render them into the picture with `EXPORT_VIDEO` if they must travel.
- **Importing project files** — `IMPORT_INTERCHANGE { file_url | content, format, offset_sec, fps }` places each clip with a media reference as a layer at its time, in-point and speed, titles as text layers and markers as timeline markers. Clips without a playable media reference (an EDL names reels, not files) are listed in `outputs.unresolved` for relinking.
- **Subtitle files** — `EXPORT_SUBTITLES { format: "srt" | "vtt" | "ass" | "scc" | "ttml", remove_fillers, language, name }` writes one cue per caption chunk on the timeline. `scc` is CEA-608 CC1 pop-on at 29.97 fps drop-frame, up to four centred 32-character rows. `ttml` is the IMSC1 Text Profile. A bilingual caption's translation is its second line. Make captions first with `GENERATE_CAPTIONS`; a scene without captions fails with `SUBTITLE_EXPORT_NO_CAPTIONS`. `IMPORT_SRT` reads SRT, VTT, TTML and SCC.
- **Markers** — markers (`ADD_MARKER { time, label, color }`) and chapters are written into every interchange format, and chapters into MP4 exports; `@marker:<id | label>[±seconds]` names a marker in a step param.
- **Masters** — `EXPORT_VIDEO`:
  - `format: "mov"` with `codec: prores_proxy | prores_lt | prores_422 | prores_422_hq | prores_4444 | prores_4444_xq` (10-bit, at Apple's data rates, 24-bit PCM audio);
  - `format: "exr_sequence"` (linear-light OpenEXR frames + WAV in a ZIP, premultiplied alpha), `format: "png_sequence"`, `format: "webm"` (VP9, alpha), `format: "gif"` (animated GIF, no audio);
  - `alpha: "straight" | "premultiplied"` or `transparent_background: true` renders the canvas transparent; alpha survives post effects;
  - `broadcast_safe: true` legalizes luma (soft shoulder from 97 % into 16–235 / 64–940) and chroma at the encode, and the delivery check measures the file for out-of-range pixels (EBU R103); Y'CbCr formats only;
  - an impossible format / codec combination is refused with `EXPORT_DELIVERY_UNSUPPORTED`, naming one that works.
- **Camera log input** — `COLOR_SPACE_TRANSFORM { layer_id, input_color_profile }` (Sony S-Log3, ARRI LogC3 / LogC4, Panasonic V-Log, Canon Log 3, Apple Log, or a Rec.709 / sRGB / Rec.2020 / PQ / HLG tag) converts the clip at decode on export, before any grade. The browser preview does not convert log footage yet.
- **Timecode window** — `BURN_IN_TIMECODE { source: "record" | "source", start_timecode, position }` draws a SMPTE readout of any length, drop-frame at 29.97 / 59.94; the renderer formats each frame.
- **Lottie** — `EXPORT_LOTTIE { format: "json" | "lottie", fps, embed_images }` writes shape, text, solid, image, null and group layers with keyframes, eases, motion paths, masks and mattes; `IMPORT_LOTTIE` turns a Lottie file into editable layers. Both list what did not convert in `outputs.unconverted` (video and audio layers, effects and 3D do not export).

## Response fields (direct calls)

- `success` (boolean): every step ran (a batch is atomic unless `allow_partial` is set).
- `status` (string): `completed`; `running` (the call outlived the wait and keeps running: follow its `dc_…` `taskId` with `check_task_status`, or resend the identical call, which is never applied twice); or a failure with `failureCode` (`INVALID_PARAMS` lists every bad param before anything runs; `BATCH_STEP_FAILED` names `failedStepIndex`, nothing saved).
- `projectId` (string): the project; pass it as `project_id` on every later call.
- `stepReceipts` (array): one receipt per step, listing `createdLayerIds`.
- `finishingApplied` / `structuralChanges`: what the structural finishing pass (safe zones, timeline reconcile, layout) changed after the steps.
- `jobId` (string, optional): an export still rendering; poll `check_job_status` with `wait: true`.
- `videoUrl` (string, optional): the exported file.

Results are unverified until you look: check them with `render_preview` and `VERIFY_EDIT` before `EXPORT_VIDEO`.
