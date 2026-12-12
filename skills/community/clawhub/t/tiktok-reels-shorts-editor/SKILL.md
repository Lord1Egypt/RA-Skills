---
name: tiktok-reels-shorts-editor
description: "Edit and reframe 16:9 videos into 9:16 vertical short-form videos for TikTok, Instagram Reels, and YouTube Shorts (短视频 / 视频剪辑) across all reel genres (talking head, cooking/overhead hands, dancing/full-body performance, wedding ceremonies, sports play, pets/animals, screen/product demos) with 6-mode computer-vision subject reframing, 21 editorial title templates, and 219 animated captions."
version: 1.1.4
author: levea_ai
license: MIT
---

# Vertical Short-Form Video Editor (All Reel Genres & 6-Mode Subject Reframing)

Reframe horizontal 16:9 footage into 9:16 vertical short-form videos with per-shot computer-vision subject classification (`talking_person`, `demo`, `performer`, `wedding`, `play`, `animal`), burned-in text protection, 21 editorial title templates, and 219 word-synced captions.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=tiktok-reels-shorts-editor
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`; set `LEVEA_ENABLE_AUTONOMOUS=1` on the local stdio server to also list `autonomous_edit`).
  4. Describe the edit you want in plain language; the tool returns a project ID and, after export, an MP4 URL.

## When to use

- Converting 16:9 landscape footage into a 9:16 vertical aspect ratio for TikTok, Instagram Reels, or YouTube Shorts.
- Keeping the true subject centered within the 9:16 vertical frame across camera cuts — whether that subject is a talking speaker, overhead cooking hands/dishes, a full-body dancer/athlete, a wedding couple, a multi-player sports play, or a pet.
- Trimming a long clip into a 15-to-60 second vertical short with hook titles, step/callout badges, and word-synced captions.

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
  "prompt": "Trim this clip to the strongest 30-second hook, reframe to 9:16 vertical with speaker tracking, and add bottom captions.",
  "project_id": "project_example_01"
}
```

## Capabilities

- 9:16 vertical canvas configuration (1080x1920).
- Face-tracked crop framing with hard cut snapping at shot boundaries.
- Hook-anchored segment trimming for short-form duration targets.
- Captions and motion graphics that never cover a face, verified on the rendered frames.

## Response fields

- `success` (boolean): True when the edit and verification passed.
- `status` (string): One of `completed`, `waiting`, `awaiting_input`, or `failed`.
- `projectId` (string): Active project identifier for subsequent edits.
- `projectRevision` (number): Committed project revision number.
- `videoUrl` (string, optional): Rendered MP4 download URL when export completes.
- `verificationReport` (object): `status` is `verified`, `rejected`, `unverified`, or `not_applicable`, with each failed check and what repair tried.
- `qualityNotes` (array, optional): Advisory notes about the result.
- `jobId` (string, optional): Async render job identifier for status polling via `check_job_status`.
