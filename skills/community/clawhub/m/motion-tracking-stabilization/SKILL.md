---
name: motion-tracking-stabilization
description: "Stabilize shaky video (non-destructive stabilizer (smoothed camera path, border-hiding zoom, rolling-shutter correction)), solve 3D camera tracker anchors, track 2D regions/points with rotation and scale, and attach graphics or props to moving hands and objects."
version: 1.0.8
author: levea_ai
license: MIT
---

# Motion Tracking, 3D Camera Solve, and Warp Stabilization

Track 2D regions and points with rotation and scale, attach graphics to hands or live track nulls, solve 3D camera movement for perspective scene anchors, and run non-destructive warp stabilization.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Perplexity, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=motion-tracking-stabilization
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`).
  4. Call `source_map` with your `video_url`: it creates a project and returns its project ID (pass it as `project_id` on every later call); `EXPORT_VIDEO` returns the MP4 URL.

## When to use

- Pinning callouts, labels, arrows, or stickers to moving objects, faces, or hands in video footage.
- Replacing flat screens, signs, or walls using planar tracking and perspective corner-pinning.
- Placing text or graphics into 3D space on floors, walls, or tables with true perspective and parallax using a monocular 3D camera solve.
- Smoothing shaky handheld or vehicle footage using non-destructive warp stabilization.

## Tool interface

<!-- surface:start name=skill-surface -->
**On the Levea MCP server** (`https://api.livecore.ai/api/v1/misc/mcp`, or `npx -y levea-mcp-server`): your agent plans the edit and the direct tools run it — `search_tools` → `source_map` → `execute_batch` → `render_preview` (look; fix with another `execute_batch`) → `VERIFY_EDIT` → `EXPORT_VIDEO`, with `get_action_schema` for exact params and `search_skills` / `load_skill` for craft playbooks.
`levea-mcp-server` 0.8.15 lists 37 tools, the same on the hosted endpoint and with npx; Levea does not plan edits from a prompt for agents (the old autonomous tools were removed).
<!-- surface:end -->

Plan the edit yourself and drive Levea's direct tools: `search_tools` → `source_map` → `execute_batch` → `render_preview` → `VERIFY_EDIT` → `EXPORT_VIDEO` (the same tools on the MCP server and in the OpenClaw plugin). Call `search_skills` / `load_skill` for this craft's playbook, `get_action_schema` for exact params, then run the planned canonical actions with `execute_batch` and check them with `render_preview`.

### Example tool input

For "Stabilize the shaky handheld clip without re-encoding, pin a price tag onto the car with rotation follow, and anchor a title onto the floor plane as the camera moves", plan the edit as canonical actions:

```json
{
  "project_id": "project_example_01",
  "actions": [
    { "action": "STABILIZE_VIDEO", "params": { "layer_id": "@primary", "apply": "transform" } },
    { "action": "CREATE_LAYER", "params": { "type": "text", "text": "$24,990", "start_time": 0, "duration": 6 } },
    { "action": "TRACK_MOTION", "params": { "layer_id": "@primary", "mode": "point", "follow_layer_id": "@last", "track_object": "car", "rotation_follow": true, "attach_mode": "live" } },
    { "action": "CREATE_LAYER", "params": { "type": "text", "text": "SHOWROOM", "start_time": 6, "duration": 5 } },
    { "action": "TRACK_MOTION", "params": { "layer_id": "@primary", "mode": "camera", "follow_layer_id": "@last", "track_object": "floor", "surface": "plane" } }
  ]
}
```

(An `execute_batch` call; check each action's params with `get_action_schema`.)

## Capabilities

- 2D Region & Point Tracking: feature-region tracking that measures position, in-plane rotation, and scale with per-frame confidence and occlusion recovery.
- Live Track Parenting: After Effects null-style parenting with pixel or bounding-box-relative offsets, scale follow, and rotation follow that survive later trims, splits, and speed changes.
- Hand & Palm Attachment: keypoint-based palm tracking that follows the hand, scales with depth, and hides while out of view.
- Planar & 3D Camera Tracking: 4-corner perspective pinning for screen replacement, and monocular 3D camera solve for world-anchored 3D layers.
- Non-Destructive Warp Stabilizer: camera-path smoothing with max-scale relaxation and border-hiding auto-scale.

## Response fields (direct calls)

- `success` (boolean): every step ran (a batch is atomic unless `allow_partial` is set).
- `status` (string): `completed`; `running` (the call outlived the wait and keeps running: follow its `dc_…` `taskId` with `check_task_status`, or resend the identical call, which is never applied twice); or a failure with `failureCode` (`INVALID_PARAMS` lists every bad param before anything runs; `BATCH_STEP_FAILED` names `failedStepIndex`, nothing saved).
- `projectId` (string): the project; pass it as `project_id` on every later call.
- `stepReceipts` (array): one receipt per step, listing `createdLayerIds`.
- `finishingApplied` / `structuralChanges`: what the structural finishing pass (safe zones, timeline reconcile, layout) changed after the steps.
- `jobId` (string, optional): an export still rendering; poll `check_job_status` with `wait: true`.
- `videoUrl` (string, optional): the exported file.

Results are unverified until you look: check them with `render_preview` and `VERIFY_EDIT` before `EXPORT_VIDEO`.
