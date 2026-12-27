---
name: after-effects-motion-graphics
description: "Create After Effects-style motion graphics: title cards, lower thirds, kinetic typography, 3D extruded bevelled titles, 3D null parenting rigs, 3D scene lights & camera DOF, shape layers with Trim Paths, Repeaters & Merge Paths, C1/roving/hold/loop Bezier motion paths, stacked text animators, path keyframes with morph, kinetic-type physics, Lottie import / export, and 180° shutter motion blur."
version: 1.0.8
author: levea_ai
license: MIT
---

# After Effects Shape Layers, Keyframe Graph, 3D Rigs, and Text Animators

Author After Effects-grade shape layers with Trim Paths, Repeaters, Merge Paths, linear/radial gradients, and SDF modifiers, spatial Bezier motion paths with auto-orient, roving/hold/continuous (`C1`)/easy-ease/loop-in/loop-out graph-editor velocity curves, always-on 180° shutter-integral motion blur, stacked per-character 3D text animators, 3D null parenting rigs with spot/point/directional/ambient lights and physical camera DOF, and 3D extruded bevelled titles.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Perplexity, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=after-effects-motion-graphics
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`).
  4. Call `source_map` with your `video_url`: it creates a project and returns its project ID (pass it as `project_id` on every later call); `EXPORT_VIDEO` returns the MP4 URL.

## When to use

- Drawing vector shapes, custom SVG Bezier paths, boolean Merge Paths (`add`, `subtract`, `intersect`, `exclude_intersections`), linear/radial shape gradients, arrows, underlines, and outlines onto the frame using arc-length Trim Paths and miter/bevel/round stroke joins.
- Building geometric bursts, echoed rings, and step-and-repeat grids with the After Effects Repeater (per-copy offset/scale/rotation, start-to-end opacity ramp) and shape modifiers (pucker & bloat, zig zag, wiggle paths, round corners, offset paths).
- Animating layers along curved spatial Bezier motion paths with auto-orient, roving constant-speed keyframes, hold steps, continuous (`C1`) auto-smooth tangents, easy-ease (`0.333` influence) velocity handles, `loop_in` / `loop_out` (`cycle`, `pingpong`, `offset`, `continue`), always-on 180° shutter-integral motion blur, layer echo motion trails, or posterize time at 60 fps.
- Rigging 3D scenes with invisible 3D Null controllers (`type: "null"`, `parent_id` chains up to 8 levels deep), 3D scene lights (`point`, `spot`, `directional`, `ambient` with `cone_angle`, `softness`, `falloff`, `radius`, `target`), physical 3D camera Depth of Field (`camera_dof_enabled`, `camera_focus_distance`, `camera_aperture`, `camera_focal_length`), stacked per-character 3D text animators (`text_animators[]` with `ramp_up`/`ramp_down`/`triangle`/`round`/`smooth` selectors and path text), and real 3D extruded, bevelled hero titles with PBR materials (chrome, metal, glossy, glass, brushed metal).

## Tool interface

<!-- surface:start name=skill-surface -->
**On the Levea MCP server** (`https://api.livecore.ai/api/v1/misc/mcp`, or `npx -y levea-mcp-server`): your agent plans the edit and the direct tools run it — `search_tools` → `source_map` → `execute_batch` → `render_preview` (look; fix with another `execute_batch`) → `VERIFY_EDIT` → `EXPORT_VIDEO`, with `get_action_schema` for exact params and `search_skills` / `load_skill` for craft playbooks.
`levea-mcp-server` 0.8.15 lists 37 tools, the same on the hosted endpoint and with npx; Levea does not plan edits from a prompt for agents (the old autonomous tools were removed).
<!-- surface:end -->

Plan the edit yourself and drive Levea's direct tools: `search_tools` → `source_map` → `execute_batch` → `render_preview` → `VERIFY_EDIT` → `EXPORT_VIDEO` (the same tools on the MCP server and in the OpenClaw plugin). Call `search_skills` / `load_skill` for this craft's playbook, `get_action_schema` for exact params, then run the planned canonical actions with `execute_batch` and check them with `render_preview`.

### Example tool input

For "Open with a 3D extruded chrome title that says LAUNCH DAY with a dolly-in camera move, then a gold stroked circle with a 5-copy repeater that draws on via trim_end from 0 to 1 over 2 seconds", plan the edit as canonical actions:

```json
{
  "project_id": "project_example_01",
  "actions": [
    { "action": "PLAN_MOTION_GRAPHICS", "params": { "intent": "Open on the launch title", "start_time": 0, "duration": 4, "title_3d": { "text": "LAUNCH DAY", "material": "chrome", "camera_move": "dolly_in" } } },
    { "action": "CREATE_LAYER", "params": { "type": "shape", "shape": "circle", "stroke_only": true, "border_width": 6, "border_color": "#D4AF37", "repeater_count": 5, "repeater_scale": 1.15, "trim_end": 0, "width": 320, "height": 320, "start_time": 4, "duration": 4 } },
    { "action": "SET_KEYFRAME", "params": { "layer_id": "@last", "property": "trim_end", "t": 6, "value": 1, "easing": "easy_ease" } }
  ]
}
```

(An `execute_batch` call; check each action's params with `get_action_schema`.)

## Capabilities

- Shape Layer Trim Paths, Repeater & Merge Paths: arc-length trim start/end/offset, dash arrays, miter/bevel/round stroke joins & caps with miter limit, linear & radial shape gradients, boolean Merge Paths (`add`, `subtract`, `intersect`, `exclude_intersections` across `shape_paths[]`), and repeaters with compounded per-copy offset, scale, rotation, anchor, and opacity ramp.
- Shape Modifiers: pucker & bloat, round corners, zig zag, wiggle paths, and offset paths.
- Keyframe Graph, Spatial Paths & Always-On 180° Shutter Motion Blur: value-space cubic Bezier velocity/influence easing, easy-ease (`0.333` influence), continuous (`C1`) auto-smooth tangents, hold keyframes, roving constant-speed spatial Bezier motion paths with auto-orient, `loop_in` and `loop_out` (`cycle`, `pingpong`, `offset`, `continue`), always-on 180° velocity-gated shutter-integral motion blur across moving video/shape/solid/group/caption layers, layer echo ghost trails, and posterize time on a 60 fps default motion-design timeline.
- Stacked AE Text Animators & Path Typography: multi-selector `text_animators[]` (`ramp_up`, `ramp_down`, `triangle`, `round`, `smooth` shapes, `based_on: chars | chars_no_spaces | words | lines`, `anchor_point_grouping: char | word | line | all`), per-character 3D `rotate_x` / `rotate_y` / `rotate_z`, per-character `fill_color` / `stroke_color` / `tracking` / `blur`, wiggly selectors, and text on a path (`circle`, `arc`, `wave`, `custom` SVG with perpendicular & force-alignment controls).
- 3D Null Rigs, 3D Scene Lights, Camera DOF & Extruded 3D Titles: invisible 3D Null transform controllers (`type: "null"`, `parent_id` chains up to 8 levels deep), 3D scene lights (`point`, `spot`, `directional`, `ambient` with `cone_angle`, `softness`, `falloff`, `radius`, `target`), physical 3D camera Depth of Field (`camera_dof_enabled`, `camera_focus_distance`, `camera_aperture`, `camera_focal_length`), and true extruded 3D glyph geometry with customizable depth, bevel width/rings, 7 PBR materials, 5 environment lighting rigs, and 6 camera moves.
- Path keyframes and morph: a shape layer's `shape_path` is an After Effects-style path (`vertices`, `in_tangents`, `out_tangents`, `closed`, in layer px from the box's top-left) or a keyframe track of paths, `{ keyframes: [{ t, v: <path>, easing }] }`. Every vertex and tangent moves at the key's ease; keys with different vertex counts morph (the path with fewer vertices is resampled at equal arc length). `path_units: "layer_px"` draws an `svg_path` at its own coordinates instead of fitting it to the box. Masks take the same path tracks (`mask_shape_path`, `masks[].path`).
- Character animators across a whole title: a text animator's range selector with `scope: "layer"` sweeps every character of the layer in reading order (Fade Up Characters, Typewriter), so a multi-word title builds letter by letter across the line without re-centring; stroke hue / saturation / brightness / opacity are animator channels too.
- Physics: `motion_stretch` / `motion_stretch_max` squash and stretch a layer along its velocity (volume preserving); `kinetic_physics: "drop_stack" | "scatter_settle"` (with `kinetic_physics_unit: "word" | "letter"`, gravity, restitution, friction, stagger, squash) drops or scatters words or letters that collide on their drawn glyphs and settle. Springs, wiggle and bounce run on physical time. Render preparation slows a keyframed move of readable text that is too fast to read inside its read window.
- Lottie: `EXPORT_LOTTIE { format: "json" | "lottie" }` writes the timeline's shape, text, solid, image, null and group layers with their keyframes, eases, motion paths, masks and mattes as Bodymovin JSON or dotLottie; `IMPORT_LOTTIE { lottie_url | lottie_json }` turns a Lottie file into editable layers in one group. Both list what did not convert in `outputs.unconverted` (video, audio, effects and 3D do not export).
- Keyframe references: `@kf:<layer>.<property>[<index> | <seconds>s]` names a keyframe in `MOVE_KEYFRAME`, `REMOVE_KEYFRAME` or `SET_KEYFRAME` (negative index counts from the end) and fills `layer_id` / `property` when the step leaves them out.

## Response fields (direct calls)

- `success` (boolean): every step ran (a batch is atomic unless `allow_partial` is set).
- `status` (string): `completed`; `running` (the call outlived the wait and keeps running: follow its `dc_…` `taskId` with `check_task_status`, or resend the identical call, which is never applied twice); or a failure with `failureCode` (`INVALID_PARAMS` lists every bad param before anything runs; `BATCH_STEP_FAILED` names `failedStepIndex`, nothing saved).
- `projectId` (string): the project; pass it as `project_id` on every later call.
- `stepReceipts` (array): one receipt per step, listing `createdLayerIds`.
- `finishingApplied` / `structuralChanges`: what the structural finishing pass (safe zones, timeline reconcile, layout) changed after the steps.
- `jobId` (string, optional): an export still rendering; poll `check_job_status` with `wait: true`.
- `videoUrl` (string, optional): the exported file.

Results are unverified until you look: check them with `render_preview` and `VERIFY_EDIT` before `EXPORT_VIDEO`.
