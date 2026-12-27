---
name: vfx-compositing-keying
description: "Composite video layers with green screen chroma key (Keylight spill suppression, Matte Choker & Light Wrap), AI background removal without green screen, object removal (tracked content-aware fill), AI rotoscoping with tracked effects, keyframed mask paths, camera-log input transforms, optical-flow pixel_motion slow-mo, AE distort & fractal noise, color grading, .cube 3D LUTs, depth bokeh camera lens blur, glow, Bezier masks, GPU VFX, and 10-bit HEVC / ProRes 4444 alpha export."
version: 1.0.9
author: levea_ai
license: MIT
---

# VFX Compositing, Keying, Optics, Distort, and 10-Bit Color Finishing

Composite video layers with Keylight screen keying, two-stage Matte Choker, foreground Light Wrap, ultra spill suppression, depth-aware camera lens blur, two-tone threshold glow, AE distort & fractal noise/match-grain shaders, optical-flow `pixel_motion` frame interpolation, linear-sRGB mipmapped scaling, ordered effect stacks, curves, selective color, .cube 3D LUTs, Bezier masks, 29 blend modes, and 10-bit HEVC / ProRes 4444 alpha delivery.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Perplexity, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=vfx-compositing-keying
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`).
  4. Call `source_map` with your `video_url`: it creates a project and returns its project ID (pass it as `project_id` on every later call); `EXPORT_VIDEO` returns the MP4 URL.

## When to use

- Keying out green or blue screens with Keylight-style screen color key, Lab/YUV/RGB color range keying, two-stage Matte Choker (`matte_choke_1` / `matte_choke_2`), ultra spill suppression (`spill_suppress_method: "ultra"`, `spill_replace_color`), and foreground Light Wrap (`light_wrap_intensity`, `light_wrap_width`, `light_wrap_background_blur`), or isolating subjects without a green screen using AI person mattes.
- Applying optical camera, distort, and noise/grain effects on footage: depth-map-driven camera lens blur with polygonal iris bokeh, optical clip lens flares, After Effects two-tone threshold glow, `turbulent_displace`, `optics_compensation`, `bulge`, `twirl`, `corner_pin`, `displacement_map` (`displacement_source_layer_id`), `fractal_noise`, and `match_grain`.
- Retiming clips with bidirectional pyramidal Lucas-Kanade optical flow (`frame_blending: "pixel_motion"` or `"frame_mix"`), stacking up to four ordered procedural effects on a single layer, applying custom SVG Bezier mask paths, feathered/inverted mattes, track mattes, or placing titles and graphics behind the foreground subject.
- Removing an object from footage (a cup, a sign, a logo, a boom mic, a stray person far in the background) with `REMOVE_OBJECT`, or isolating one object through a shot with `ROTO_OBJECT` (cut it out, keep it in colour while the rest goes black and white, or give it a tracked glow / outline).
- Bringing camera-log footage (Sony S-Log3, ARRI LogC3 / LogC4, Panasonic V-Log, Canon Log 3, Apple Log) into the working space with `COLOR_SPACE_TRANSFORM` before grading, and delivering broadcast-legal levels with `EXPORT_VIDEO { broadcast_safe: true }`.
- Performing per-clip precision color work and broadcast delivery: monotone cubic RGB curves, CMYK per-hue selective color, 5-point histogram levels, custom `.cube` 3D LUT files, linear-sRGB mipmapped downscaling, 10-bit HEVC (`bit_depth: 10`, TPDF dithering) MP4 export, and ProRes 4444 straight-alpha `.mov` (`format: "mov"`) export.

## Tool interface

<!-- surface:start name=skill-surface -->
**On the Levea MCP server** (`https://api.livecore.ai/api/v1/misc/mcp`, or `npx -y levea-mcp-server`): your agent plans the edit and the direct tools run it — `search_tools` → `source_map` → `execute_batch` → `render_preview` (look; fix with another `execute_batch`) → `VERIFY_EDIT` → `EXPORT_VIDEO`, with `get_action_schema` for exact params and `search_skills` / `load_skill` for craft playbooks.
`levea-mcp-server` 0.8.15 lists 37 tools, the same on the hosted endpoint and with npx; Levea does not plan edits from a prompt for agents (the old autonomous tools were removed).
<!-- surface:end -->

Plan the edit yourself and drive Levea's direct tools: `search_tools` → `source_map` → `execute_batch` → `render_preview` → `VERIFY_EDIT` → `EXPORT_VIDEO` (the same tools on the MCP server and in the OpenClaw plugin). Call `search_skills` / `load_skill` for this craft's playbook, `get_action_schema` for exact params, then run the planned canonical actions with `execute_batch` and check them with `render_preview`.

### Example tool input

For "Key out the green screen with a Keylight screen color key and despill, blur the background plate with a hexagonal camera lens blur, and add a two-tone cyan-to-magenta threshold glow on the logo", plan the edit as canonical actions (`bg_plate_01` and `logo_01` stand for the layer ids `timeline_view` lists):

```json
{
  "project_id": "project_example_01",
  "actions": [
    { "action": "APPLY_VFX", "params": { "fx_type": "screen_color_key", "target_layer_id": "@primary", "screen_key_color": "#00FF00", "screen_key_despill": 1 } },
    { "action": "APPLY_VFX", "params": { "fx_type": "camera_lens_blur", "target_layer_id": "bg_plate_01", "lens_blur_iris": "hexagon", "lens_blur_radius": 40, "lens_blur_use_depth": true } },
    { "action": "APPLY_VFX", "params": { "fx_type": "glow", "target_layer_id": "logo_01", "glow_radius": 30, "glow_threshold": 0.6, "glow_color": "#00FFFF", "glow_color_b": "#FF00FF" } }
  ]
}
```

(An `execute_batch` call; check each action's params with `get_action_schema`.)

## Capabilities

- Keylight-grade screen color key (gain, balance, clip black/white, despill, softness, shrink/grow, preblur), two-stage Matte Choker (`matte_choke_1` / `matte_choke_2` softness, choke, gray-level softness), Color Range key (Lab/YUV/RGB box + fuzziness), Spill Suppressor (`standard` / `ultra`, custom replace color & tint), foreground Light Wrap (background blur sampling around subject edges), and AI alpha-matte background replacement.
- Physical optics, AE distort & noise/grain: camera lens blur (polygonal iris bokeh with highlight bloom and auto-estimated depth-map focal plane), optical lens flares (keyframable light source and prime/zoom lens presets), After Effects two-tone threshold glow, `turbulent_displace`, `optics_compensation`, `bulge`, `twirl`, `corner_pin`, `displacement_map` (`displacement_source_layer_id`), `fractal_noise` (`block` / `linear` / `soft_linear` / `spline`, `turbulent_sharp` / `swirly`, octaves, evolution), and `match_grain`.
- Optical-flow retime, precision color & 10-bit delivery: `frame_blending: "pixel_motion"` (bidirectional pyramidal Lucas-Kanade optical flow with occlusion + RGB chroma confidence) and `"frame_mix"`, linear-sRGB mipmapped downscaling, monotone cubic curves (master/R/G/B), CMYK per-range selective color (reds through blacks), 5-point levels, custom `.cube` 1D/3D LUTs, 30+ cinematic color looks, 10-bit HEVC (`bit_depth: 10` with TPDF dithering), and ProRes 4444 straight-alpha `.mov` (`format: "mov"`).
- Layer compositing: procedural VFX presets (`search_tools { catalog: "vfx", query }` lists each with its `fx_type` and params; `get_action_schema { action: "APPLY_VFX", params_for_fx: "<fx_type>" }` returns one effect's params), ordered multi-effect stacks (up to 4 chained effects per layer), SVG Bezier masks, feathered/inverted mattes, track mattes, universal behind-subject occlusion, and all 29 After Effects blend modes.

- Object removal: `REMOVE_OBJECT { layer_id, target | box | point, at_time, start_time, end_time, fill_method }` tracks the object (from words, a box or a point on the frame at `at_time`), fills the background behind it (`fill_method: "object"` for a moving camera or object, `"surface"` for a flat or textured background, `"edge_blend"` for small objects), and measures every filled piece against its source before swapping it in. The original media stays the media of record. A lost or unstable track, an object too large to fill, or a fill that fails the measurement is refused with a typed code (`OBJECT_NOT_FOUND`, `OBJECT_MASK_LOST`, `OBJECT_MASK_UNSTABLE`, `OBJECT_TOO_LARGE`, `OBJECT_REMOVAL_TOO_MANY_PIECES`, `OBJECT_REMOVAL_QUALITY_FAILED`) and nothing changes. Prefer a `box` or `point` seed: a `target` in words needs the object detector on the server.
- AI rotoscoping: `ROTO_OBJECT { layer_id, box | point | target, effect }` builds a tracked matte of one object as a hidden matte layer and adds the effect: `cutout` (the object on its own layer, e.g. to put a title behind it), `color_isolate`, `glow`, `outline` (`halo_color`, `halo_width`), or `matte` only. `feather` softens its edge. A cropped clip, or a box at a different aspect from the frame, is refused (`ROTO_FRAMING_UNSUPPORTED`).
- Animated masks: `mask_shape_path` and each `masks[]` entry's `path` take a path (vertices with in / out tangents) or a keyframe track of paths; keys with different vertex counts morph. Feather and expansion animate too.
- Camera log and legal levels: `COLOR_SPACE_TRANSFORM { layer_id, input_color_profile }` (`sony_slog3_sgamut3`, `sony_slog3_sgamut3cine`, `arri_logc3_awg3`, `arri_logc4_awg4`, `panasonic_vlog_vgamut`, `canon_clog3_cinema_gamut`, `apple_log`, or `rec709` / `srgb` / `rec2020` / `rec2100_pq` / `rec2100_hlg` for a missing or wrong tag) converts the clip at decode on export. The browser preview shows log footage flat for now; judge the grade on `render_preview` frames from export. `EXPORT_VIDEO { broadcast_safe: true }` legalizes luma and chroma at the encode and the delivery check measures the file (EBU R103).
- Compositing delivery: ProRes `prores_4444` / `prores_4444_xq` `.mov`, VP9 WebM, PNG sequences and OpenEXR sequences (`format: "exr_sequence"`, linear light, premultiplied alpha) keep alpha through post effects (`alpha: "straight" | "premultiplied"`, `transparent_background: true`).

### Keying tip

Keep `chroma_key_similarity` low, around 0.1–0.2, and raise it in small steps while checking `render_preview` frames: higher values start erasing skin and hair. Remove green spill with the spill controls rather than by widening the key, and choke the matte edge with `matte_choke_1` / `matte_choke_2`. A keyed subject needs something behind it (a background clip, image or `BACKGROUND_REPLACE`); a key over nothing shows the canvas colour.

## Response fields (direct calls)

- `success` (boolean): every step ran (a batch is atomic unless `allow_partial` is set).
- `status` (string): `completed`; `running` (the call outlived the wait and keeps running: follow its `dc_…` `taskId` with `check_task_status`, or resend the identical call, which is never applied twice); or a failure with `failureCode` (`INVALID_PARAMS` lists every bad param before anything runs; `BATCH_STEP_FAILED` names `failedStepIndex`, nothing saved).
- `projectId` (string): the project; pass it as `project_id` on every later call.
- `stepReceipts` (array): one receipt per step, listing `createdLayerIds`.
- `finishingApplied` / `structuralChanges`: what the structural finishing pass (safe zones, timeline reconcile, layout) changed after the steps.
- `jobId` (string, optional): an export still rendering; poll `check_job_status` with `wait: true`.
- `videoUrl` (string, optional): the exported file.

Results are unverified until you look: check them with `render_preview` and `VERIFY_EDIT` before `EXPORT_VIDEO`.
