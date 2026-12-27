---
name: tiktok-reels-shorts-editor
description: "Edit and reframe 16:9 videos into 9:16 vertical short-form videos for TikTok, Instagram Reels, and YouTube Shorts (短视频 / 视频剪辑) across all reel genres (talking head, cooking/overhead hands, dancing/full-body performance, wedding ceremonies, sports play, pets/animals, screen/product demos) with 6-mode computer-vision subject reframing, 21 editorial title templates, measured reel styles, one-call reel layouts, and animated captions."
version: 1.1.5
author: levea_ai
license: MIT
---

# Vertical Short-Form Video Editor (All Reel Genres & 6-Mode Subject Reframing)

Reframe horizontal 16:9 footage into 9:16 vertical short-form videos with per-shot computer-vision subject classification (`talking_person`, `demo`, `performer`, `wedding`, `play`, `animal`), burned-in text protection, 21 editorial title templates, and word-synced captions.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Perplexity, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=tiktok-reels-shorts-editor
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`).
  4. Call `source_map` with your `video_url`: it creates a project and returns its project ID (pass it as `project_id` on every later call); `EXPORT_VIDEO` returns the MP4 URL.

## When to use

- Converting 16:9 landscape footage into a 9:16 vertical aspect ratio for TikTok, Instagram Reels, or YouTube Shorts.
- Keeping the true subject centered within the 9:16 vertical frame across camera cuts — whether that subject is a talking speaker, overhead cooking hands/dishes, a full-body dancer/athlete, a wedding couple, a multi-player sports play, or a pet.
- Trimming a long clip into a 15-to-60 second vertical short with hook titles, step/callout badges, and word-synced captions.
- Recreating a known reel look (beat montage, photo zoom loop, sticker collage, grid build, colour return, countdown, timelapse, tutorial, screen-demo ad, aftermovie) from the `reel-styles` craft skill, or building a beat-timed grid, sticker collage or nested photo zoom in one call.

## How Levea Reframes Every Kind of Reel (`VERTICAL_REFRAME` / `ASSEMBLE_PICTURE_EDIT`)

Every sub-shot (split at cut boundaries) is analyzed in its own played source window using typed computer-vision detectors rather than a blind center crop or a face-only tracker:

| Reel Genre | Subject Mode | How `VERTICAL_REFRAME` Frames It | Recommended Parameters & Genre Skill |
| :--- | :--- | :--- | :--- |
| **Talking-Head / Podcast / Interview** | `talking_person` | 68-point face & active-mouth tracking (`face height >= 10%`), rule-of-thirds eye-line composition, hard-cut snapping at shot boundaries, and automatic **2-up vertical split-screen (`split_screen`)** when two speakers converse simultaneously. | `VERTICAL_REFRAME { mode: "track_face" }` (or `"auto"`). Load `retention-reel` or `talking-head-podcast-recut`. |
| **Cooking / Recipe / Overhead Hands / Product Demo** | `demo` + `screens` | Overhead cooking shots have no talking face (or only arms from above, aspect `< 1.3`). Open-vocabulary detection tracks **working hands + the bowl/pan/dish or held product screen** at 3 fps on a critically damped zero-lag path. Overhead arms (`aspect < 1.3`) are rejected from `performer` so the 9:16 crop stays locked on the food/hands, keeping held screens and dishes whole. | `VERTICAL_REFRAME { mode: "auto" }` (or `"track_action"`), `TITLE_CARD { template: "step_indicator" }`, `COLOR_GRADE { color_preset: "warm" }`. Load `recipe-video`. |
| **Dancing / Music Performance / Fitness / Full-Body** | `performer` | When a person's full body is the subject (`body height >= 30%`, standing aspect `>= 1.3`, face `< 12%` or unseen), frames the **full-body bounding box** with velocity lead-room and drops zoom push-ins when choreography spans wider than a tight crop so limbs are never cut off. Musical cuts snap to bar/phrase lines. | `VERTICAL_REFRAME { mode: "track_person" }` (or `"track_action"`). Load `music-video-production` or `fitness-video`. |
| **Wedding / Ceremony / Couple Two-Shots** | `wedding` | Pass `force_single_speaker: true` on `VERTICAL_REFRAME` so bridesmaids/groomsmen in the background never trigger a 2-up podcast split-screen. When bride & groom stand together in a two-shot, `auto` uses designed group framing instead of cropping one partner out; ceremony beats stay in strict forward chronological order. | `VERTICAL_REFRAME { mode: "auto", force_single_speaker: true }`. Load `wedding-highlight` or `wedding-india`. |
| **Sports / Group Dance / Multi-Person Action** | `play` | When `>= 3` full-body people move simultaneously, tracks the **ball** when visible; otherwise follows the **optical-flow motion center** or the **densest player cluster** with motion lead-room. | `VERTICAL_REFRAME { mode: "track_action" }`. Load `sports-highlight`. |
| **Pets & Animals** | `animal` | Tracks the detected animal and expands the 9:16 crop box to include the owner/person beside the pet whenever both fit inside one 9:16 frame. | `VERTICAL_REFRAME { mode: "auto" }`. |
| **Burned-In Source Text / Slides / UI** | `text_safe` | Detects burned-in subtitles, scoreboards, or slides on every shot and shifts the 9:16 crop so text lines are either 100% inside the 9:16 frame or cleanly outside — never sliced mid-word. | Automatic on all `VERTICAL_REFRAME` crop modes. |

## Tool interface

<!-- surface:start name=skill-surface -->
**On the Levea MCP server** (`https://api.livecore.ai/api/v1/misc/mcp`, or `npx -y levea-mcp-server`): your agent plans the edit and the direct tools run it — `search_tools` → `source_map` → `execute_batch` → `render_preview` (look; fix with another `execute_batch`) → `VERIFY_EDIT` → `EXPORT_VIDEO`, with `get_action_schema` for exact params and `search_skills` / `load_skill` for craft playbooks.
`levea-mcp-server` 0.8.15 lists 37 tools, the same on the hosted endpoint and with npx; Levea does not plan edits from a prompt for agents (the old autonomous tools were removed).
<!-- surface:end -->

Plan the edit yourself and drive Levea's direct tools: `search_tools` → `source_map` → `execute_batch` → `render_preview` → `VERIFY_EDIT` → `EXPORT_VIDEO` (the same tools on the MCP server and in the OpenClaw plugin). Call `search_skills` / `load_skill` for this craft's playbook, `get_action_schema` for exact params, then run the planned canonical actions with `execute_batch` and check them with `render_preview`.

### Example tool input

For "Trim this clip to the strongest 30-second hook, reframe to 9:16 vertical with speaker tracking, and add bottom captions", plan the edit as canonical actions:

```json
{
  "project_id": "project_example_01",
  "actions": [
    { "action": "SET_SOURCE_RANGE", "params": { "layer_id": "@primary", "source_in": 0, "source_out": 30, "use_highlight_window": true } },
    { "action": "VERTICAL_REFRAME", "params": { "aspect_ratio": "9:16", "mode": "track_face" } },
    { "action": "GENERATE_CAPTIONS", "params": { "position": "bottom" } }
  ]
}
```

(An `execute_batch` call; check each action's params with `get_action_schema`.)

## Capabilities

- 9:16 vertical canvas configuration (1080x1920).
- Face-tracked crop framing with hard cut snapping at shot boundaries.
- Hook-anchored segment trimming for short-form duration targets.
- Captions and motion graphics that never cover a face, verified on the rendered frames.
- Reel style library: `search_skills { query: "reel styles" }` → `load_skill { skill_id: "reel-styles" }` gives measured short-form styles, each with the shot list it needs, its measured numbers (length, cut-rate curve, shot lengths, cuts on beats, colour and text targets), an ordered direct-tool recipe, `render_preview` checkpoints and its limits. `read_skill_resource` opens one style file (`references/INDEX.md` picks by footage and rhythm).
- Reel layouts in one call, timed on the music: run `DETECT_BEATS`, then bind its `beat_times` (never invented times) to `SPLIT_SCREEN { layout: "bento" | "mosaic" | "grid", entrance: "staggered_pop", appear_times, tile_exits }` (tiles that arrive and leave on beats), `GENERATE_SLIDESHOW { style: "sticker_collage", appear_times }` (pictures pop in at a slight tilt and build a collage over the footage), or `GENERATE_SLIDESHOW { style: "nested_zoom", land_times }` (each photo hides in a calm spot of the one before and the camera zooms through so it lands full-frame on its beat; it loops). A hiding spot that cannot be measured is refused (`NESTED_ZOOM_SPOT_UNMEASURED`); give it with `hide_at`.
- Rhythm: `source_map` shows the measured beats of music in the source footage and its energy peaks; `VERIFY_EDIT { depth: "measured", genre }` reports the share of cuts on a beat against chance, cut density and the median shot against the genre's pacing band (`outputs.craft_report.rhythm`). A low beat share points to `PACING_BEAT_SYNC`.
- Delivery: `EXPORT_VIDEO` keeps footage at its own frames by default; `frame_rate_mode: "ultra_smooth"` (opt-in, slower) interpolates 24 / 25 / 30 fps footage up to 50–60 fps for smooth-motion reels.

## Response fields (direct calls)

- `success` (boolean): every step ran (a batch is atomic unless `allow_partial` is set).
- `status` (string): `completed`; `running` (the call outlived the wait and keeps running: follow its `dc_…` `taskId` with `check_task_status`, or resend the identical call, which is never applied twice); or a failure with `failureCode` (`INVALID_PARAMS` lists every bad param before anything runs; `BATCH_STEP_FAILED` names `failedStepIndex`, nothing saved).
- `projectId` (string): the project; pass it as `project_id` on every later call.
- `stepReceipts` (array): one receipt per step, listing `createdLayerIds`.
- `finishingApplied` / `structuralChanges`: what the structural finishing pass (safe zones, timeline reconcile, layout) changed after the steps.
- `jobId` (string, optional): an export still rendering; poll `check_job_status` with `wait: true`.
- `videoUrl` (string, optional): the exported file.

Results are unverified until you look: check them with `render_preview` and `VERIFY_EDIT` before `EXPORT_VIDEO`.
