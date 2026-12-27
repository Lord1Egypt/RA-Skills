---
name: ai-b-roll-motion-graphics
description: "Insert AI B-roll cutaways, explainer video visuals, product demo callouts, documentary archive montages, data charts, lower thirds, and title cards onto video timelines."
version: 1.0.13
author: levea_ai
license: MIT
---

# B-Roll and Motion Graphics Composer

Insert contextual B-roll cutaways, animated data charts, lower thirds, and callout overlays on video timelines.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Perplexity, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=ai-b-roll-motion-graphics
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`).
  4. Call `source_map` with your `video_url`: it creates a project and returns its project ID (pass it as `project_id` on every later call); `EXPORT_VIDEO` returns the MP4 URL.

## When to use

- Adding contextual B-roll cutaways timed to spoken topics on the primary video track.
- Generating animated data visualizations, stat callouts, and lower-third titles.
- Composing split-screen or picture-in-picture visual overlays.

## Tool interface

<!-- surface:start name=skill-surface -->
**On the Levea MCP server** (`https://api.livecore.ai/api/v1/misc/mcp`, or `npx -y levea-mcp-server`): your agent plans the edit and the direct tools run it — `search_tools` → `source_map` → `execute_batch` → `render_preview` (look; fix with another `execute_batch`) → `VERIFY_EDIT` → `EXPORT_VIDEO`, with `get_action_schema` for exact params and `search_skills` / `load_skill` for craft playbooks.
`levea-mcp-server` 0.8.15 lists 37 tools, the same on the hosted endpoint and with npx; Levea does not plan edits from a prompt for agents (the old autonomous tools were removed).
<!-- surface:end -->

Plan the edit yourself and drive Levea's direct tools: `search_tools` → `source_map` → `execute_batch` → `render_preview` → `VERIFY_EDIT` → `EXPORT_VIDEO` (the same tools on the MCP server and in the OpenClaw plugin). Call `search_skills` / `load_skill` for this craft's playbook, `get_action_schema` for exact params, then run the planned canonical actions with `execute_batch` and check them with `render_preview`.

### Example tool input

For "Add a lower-third speaker title at 0:03 and an animated stat callout when a metric is mentioned", plan the edit as canonical actions (read the metric's time with `query_transcript`):

```json
{
  "project_id": "project_example_01",
  "actions": [
    { "action": "TITLE_CARD", "params": { "template": "speaker_lower_third", "headline": "Priya Shah", "subline": "Founder, Acme Labs", "start_time": 3, "duration_sec": 4 } },
    { "action": "TITLE_CARD", "params": { "template": "counter", "headline": "monthly active users", "value": 120000, "start_time": 41.5, "duration_sec": 3 } }
  ]
}
```

(An `execute_batch` call; check each action's params with `get_action_schema`.)

## Capabilities

- Contextual B-roll placement aligned to transcript timestamps.
- Animated charts, stat counters, flow diagrams, lower thirds, collage layouts, 3D extruded bevelled titles, and text or graphics placed behind the subject.
- Native After Effects shape layers with arc-length Trim Paths, Repeaters, shape modifiers (pucker & bloat, zig zag, wiggle paths, round corners, offset paths), spatial Bezier motion paths with auto-orient, graph-editor velocity easing, and echo motion trails.
- Standalone 2D and 3D character motion-graphic films with camera moves, lighting, music, and sound design.
- Every graphic placed clear of faces and reviewed by an AI critic against a craft checklist.
- Picture-in-picture and split-screen layout composition with safe-zone aware positioning.

## Response fields (direct calls)

- `success` (boolean): every step ran (a batch is atomic unless `allow_partial` is set).
- `status` (string): `completed`; `running` (the call outlived the wait and keeps running: follow its `dc_…` `taskId` with `check_task_status`, or resend the identical call, which is never applied twice); or a failure with `failureCode` (`INVALID_PARAMS` lists every bad param before anything runs; `BATCH_STEP_FAILED` names `failedStepIndex`, nothing saved).
- `projectId` (string): the project; pass it as `project_id` on every later call.
- `stepReceipts` (array): one receipt per step, listing `createdLayerIds`.
- `finishingApplied` / `structuralChanges`: what the structural finishing pass (safe zones, timeline reconcile, layout) changed after the steps.
- `jobId` (string, optional): an export still rendering; poll `check_job_status` with `wait: true`.
- `videoUrl` (string, optional): the exported file.

Results are unverified until you look: check them with `render_preview` and `VERIFY_EDIT` before `EXPORT_VIDEO`.
