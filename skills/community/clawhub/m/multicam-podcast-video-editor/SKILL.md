---
name: multicam-podcast-video-editor
description: "Edit podcasts, interviews, and multi-camera recordings (播客): waveform audio sync, active-speaker camera switching, split-screen layouts, podcast clips, and Descript/Opus Clip style transcript editing."
version: 1.0.13
author: levea_ai
license: MIT
---

# Multicam and Podcast Video Editor

Synchronize multi-camera podcast recordings by audio waveform and switch camera angles on the active speaker.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Perplexity, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=multicam-podcast-video-editor
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`).
  4. Call `source_map` with your `video_url`: it creates a project and returns its project ID (pass it as `project_id` on every later call); `EXPORT_VIDEO` returns the MP4 URL.

## When to use

- Aligning multiple camera angles and external audio tracks for a podcast or interview.
- Switching between speaker close-ups and wide two-shots based on active dialogue.
- Assembling a podcast episode with a highlight cold open.

## Tool interface

<!-- surface:start name=skill-surface -->
**On the Levea MCP server** (`https://api.livecore.ai/api/v1/misc/mcp`, or `npx -y levea-mcp-server`): your agent plans the edit and the direct tools run it — `search_tools` → `source_map` → `execute_batch` → `render_preview` (look; fix with another `execute_batch`) → `VERIFY_EDIT` → `EXPORT_VIDEO`, with `get_action_schema` for exact params and `search_skills` / `load_skill` for craft playbooks.
`levea-mcp-server` 0.8.15 lists 37 tools, the same on the hosted endpoint and with npx; Levea does not plan edits from a prompt for agents (the old autonomous tools were removed).
<!-- surface:end -->

Plan the edit yourself and drive Levea's direct tools: `search_tools` → `source_map` → `execute_batch` → `render_preview` → `VERIFY_EDIT` → `EXPORT_VIDEO` (the same tools on the MCP server and in the OpenClaw plugin). Call `search_skills` / `load_skill` for this craft's playbook, `get_action_schema` for exact params, then run the planned canonical actions with `execute_batch` and check them with `render_preview`.

### Example tool input

For "Sync all camera angles by audio waveform, cut to the active speaker, and add a 15-second cold open", plan the edit as canonical actions (the speaker cut holds each shot with built-in debouncing):

```json
{
  "project_id": "project_example_01",
  "actions": [
    { "action": "MULTI_CAM_SYNC", "params": { } },
    { "action": "PRODUCE_MULTICAM_EDIT", "params": { } },
    { "action": "CREATE_COLD_OPEN", "params": { "mode": "prepend_teaser", "target_duration_sec": 15 } }
  ]
}
```

(An `execute_batch` call; check each action's params with `get_action_schema`.)

## Capabilities

- Audio-waveform alignment across multiple camera and microphone tracks.
- Active-speaker camera switching with hysteresis debouncing.
- Reaction-shot and wide two-shot cutaways, with J/L cuts between speakers.
- Cold-open highlight hook placement at the start of the timeline.

## Response fields (direct calls)

- `success` (boolean): every step ran (a batch is atomic unless `allow_partial` is set).
- `status` (string): `completed`; `running` (the call outlived the wait and keeps running: follow its `dc_…` `taskId` with `check_task_status`, or resend the identical call, which is never applied twice); or a failure with `failureCode` (`INVALID_PARAMS` lists every bad param before anything runs; `BATCH_STEP_FAILED` names `failedStepIndex`, nothing saved).
- `projectId` (string): the project; pass it as `project_id` on every later call.
- `stepReceipts` (array): one receipt per step, listing `createdLayerIds`.
- `finishingApplied` / `structuralChanges`: what the structural finishing pass (safe zones, timeline reconcile, layout) changed after the steps.
- `jobId` (string, optional): an export still rendering; poll `check_job_status` with `wait: true`.
- `videoUrl` (string, optional): the exported file.

Results are unverified until you look: check them with `render_preview` and `VERIFY_EDIT` before `EXPORT_VIDEO`.
