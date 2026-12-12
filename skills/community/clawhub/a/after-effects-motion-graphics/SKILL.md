---
name: after-effects-motion-graphics
description: "Create After Effects-style motion graphics: title cards, lower thirds, kinetic typography, 3D extruded bevelled titles, 3D null parenting rigs, 3D scene lights & camera DOF, shape layers with Trim Paths, Repeaters & Merge Paths, C1/roving/hold/loop Bezier motion paths, stacked text animators, and 180° shutter motion blur."
version: 1.0.7
author: levea_ai
license: MIT
---

# After Effects Shape Layers, Keyframe Graph, 3D Rigs, and Text Animators

Author After Effects-grade shape layers with Trim Paths, Repeaters, Merge Paths, linear/radial gradients, and SDF modifiers, spatial Bezier motion paths with auto-orient, roving/hold/continuous (`C1`)/easy-ease/loop-in/loop-out graph-editor velocity curves, always-on 180° shutter-integral motion blur, stacked per-character 3D text animators, 3D null parenting rigs with spot/point/directional/ambient lights and physical camera DOF, and 3D extruded bevelled titles.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=after-effects-motion-graphics
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`; set `LEVEA_ENABLE_AUTONOMOUS=1` on the local stdio server to also list `autonomous_edit`).
  4. Describe the edit you want in plain language; the tool returns a project ID and, after export, an MP4 URL.

## When to use

- Drawing vector shapes, custom SVG Bezier paths, boolean Merge Paths (`add`, `subtract`, `intersect`, `exclude_intersections`), linear/radial shape gradients, arrows, underlines, and outlines onto the frame using arc-length Trim Paths and miter/bevel/round stroke joins.
- Building geometric bursts, echoed rings, and step-and-repeat grids with the After Effects Repeater (per-copy offset/scale/rotation, start-to-end opacity ramp) and shape modifiers (pucker & bloat, zig zag, wiggle paths, round corners, offset paths).
- Animating layers along curved spatial Bezier motion paths with auto-orient, roving constant-speed keyframes, hold steps, continuous (`C1`) auto-smooth tangents, easy-ease (`0.333` influence) velocity handles, `loop_in` / `loop_out` (`cycle`, `pingpong`, `offset`, `continue`), always-on 180° shutter-integral motion blur, layer echo motion trails, or posterize time at 60 fps.
- Rigging 3D scenes with invisible 3D Null controllers (`type: "null"`, `parent_id` chains up to 8 levels deep), 3D scene lights (`point`, `spot`, `directional`, `ambient` with `cone_angle`, `softness`, `falloff`, `radius`, `target`), physical 3D camera Depth of Field (`camera_dof_enabled`, `camera_focus_distance`, `camera_aperture`, `camera_focal_length`), stacked per-character 3D text animators (`text_animators[]` with `ramp_up`/`ramp_down`/`triangle`/`round`/`smooth` selectors and path text), and real 3D extruded, bevelled hero titles with PBR materials (chrome, metal, glossy, glass, brushed metal).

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
  "prompt": "Open with a 3D extruded chrome title that says LAUNCH DAY with a dolly-in camera move, add a gold stroked circle with a 5-copy repeater that draws in via trim_end from 0 to 1 over 2 seconds, and export as MP4.",
  "project_id": "project_example_01"
}
```

## Capabilities

- Shape Layer Trim Paths, Repeater & Merge Paths: arc-length trim start/end/offset, dash arrays, miter/bevel/round stroke joins & caps with miter limit, linear & radial shape gradients, boolean Merge Paths (`add`, `subtract`, `intersect`, `exclude_intersections` across `shape_paths[]`), and repeaters with compounded per-copy offset, scale, rotation, anchor, and opacity ramp.
- Shape Modifiers: pucker & bloat, round corners, zig zag, wiggle paths, and offset paths.
- Keyframe Graph, Spatial Paths & Always-On 180° Shutter Motion Blur: value-space cubic Bezier velocity/influence easing, easy-ease (`0.333` influence), continuous (`C1`) auto-smooth tangents, hold keyframes, roving constant-speed spatial Bezier motion paths with auto-orient, `loop_in` and `loop_out` (`cycle`, `pingpong`, `offset`, `continue`), always-on 180° velocity-gated shutter-integral motion blur across moving video/shape/solid/group/caption layers, layer echo ghost trails, and posterize time on a 60 fps default motion-design timeline.
- Stacked AE Text Animators & Path Typography: multi-selector `text_animators[]` (`ramp_up`, `ramp_down`, `triangle`, `round`, `smooth` shapes, `based_on: chars | chars_no_spaces | words | lines`, `anchor_point_grouping: char | word | line | all`), per-character 3D `rotate_x` / `rotate_y` / `rotate_z`, per-character `fill_color` / `stroke_color` / `tracking` / `blur`, wiggly selectors, and text on a path (`circle`, `arc`, `wave`, `custom` SVG with perpendicular & force-alignment controls).
- 3D Null Rigs, 3D Scene Lights, Camera DOF & Extruded 3D Titles: invisible 3D Null transform controllers (`type: "null"`, `parent_id` chains up to 8 levels deep), 3D scene lights (`point`, `spot`, `directional`, `ambient` with `cone_angle`, `softness`, `falloff`, `radius`, `target`), physical 3D camera Depth of Field (`camera_dof_enabled`, `camera_focus_distance`, `camera_aperture`, `camera_focal_length`), and true extruded 3D glyph geometry with customizable depth, bevel width/rings, 7 PBR materials, 5 environment lighting rigs, and 6 camera moves.

## Response fields

- `success` (boolean): True when the edit and verification passed.
- `status` (string): One of `completed`, `waiting`, `awaiting_input`, or `failed`.
- `projectId` (string): Active project identifier for subsequent edits.
- `projectRevision` (number): Committed project revision number.
- `videoUrl` (string, optional): Rendered MP4 download URL when export completes.
- `verificationReport` (object): `status` is `verified`, `rejected`, `unverified`, or `not_applicable`, with each failed check and what repair tried.
- `qualityNotes` (array, optional): Advisory notes about the result.
- `jobId` (string, optional): Async render job identifier for status polling via `check_job_status`.
