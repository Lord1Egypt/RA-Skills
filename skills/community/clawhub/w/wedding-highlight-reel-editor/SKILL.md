---
name: wedding-highlight-reel-editor
description: "Edit wedding highlights, ceremony vows, and 9:16 vertical wedding teasers (婚礼视频剪辑) with couple two-shot & single-speaker lock reframing (force_single_speaker), chronological vows/kiss continuity, reaction-first intercutting, frameless luxury wedding typography, Kodak 2383 golden-hour grading, and restrained dissolve grammar."
version: 1.0.6
author: levea_ai
license: MIT
---

# Wedding Highlight & Teaser Reel Editor

Turn wedding ceremony footage, vows, speeches, and celebration clips into a 30–60s 9:16 vertical wedding teaser or a 16:9 / 2.39:1 widescreen highlight film with vows as the narrative spine, reaction intercutting, frameless luxury typography, and golden-hour color grading.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Perplexity, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=wedding-highlight-reel-editor
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`).
  4. Call `source_map` with your `video_url`: it creates a project and returns its project ID (pass it as `project_id` on every later call); `EXPORT_VIDEO` returns the MP4 URL.

## When to use

- Creating a 9:16 vertical wedding teaser for Instagram Reels, TikTok, or YouTube Shorts from ceremony and reception footage.
- Cutting a 16:9 or 2.39:1 Cinemascope wedding highlight film anchored on the couple's vows and speeches.
- Editing Indian multi-event weddings (`wedding-india`: Haldi, Mehendi, Sangeet, Baraat, Pheras, Reception) or Western ceremonies (`wedding-highlight`).

## How Levea Reframes & Cuts Wedding Reels

1. **9:16 Wedding Teaser Reframing (`force_single_speaker: true` & Couple Group Framing):**
   - Pass `force_single_speaker: true` to `VERTICAL_REFRAME` on ceremony vows so bridesmaids, groomsmen, or guests standing behind the couple at the altar **never** trigger an unwanted 2-up podcast split-screen.
   - When the bride and groom stand together in a two-shot (`decideAutoShotFraming`), `VERTICAL_REFRAME` (`mode: "auto"`) uses a designed group framing (`designedFullBleedPlan`) so neither partner is cropped out.
   - For widescreen master highlights, keep `1920×1080` with `2.39:1` Cinemascope letterbox mattes so both partners remain framed together at the altar.
2. **Chronological Continuity & Reaction-First Vows Cutting (`EditorialCutPower`):**
   - Enforces strict forward chronological continuity across ceremony beats (arrival → vows → ring exchange → first kiss → recessional) so the climax never jumps backward to a pre-ceremony shot.
   - Intercuts vows with partner/parent reaction close-ups (*Reaction-First Cutting*) using soft dissolves (`cross_dissolve` / `fade`) while forbidding synthetic glitch, whip-pan, or flash transitions (`EditorialFamily: "wedding"`).
3. **Frameless Luxury Wedding Typography & Subtitles:**
   - Uses the `luxury_wedding_editorial` register (`Cormorant Garamond` / `Playfair Display` / `Cinzel` / `Great Vibes`, warm ivory `#FFFBEB`, slow fade-up entrance) and clean subtitles (`film-subtitle` / `analog`) with zero synthetic whoosh or pop SFX.

## Tool interface

<!-- surface:start name=skill-surface -->
**On the Levea MCP server** (`https://api.livecore.ai/api/v1/misc/mcp`, or `npx -y levea-mcp-server`): your agent plans the edit and the direct tools run it — `search_tools` → `source_map` → `execute_batch` → `render_preview` (look; fix with another `execute_batch`) → `VERIFY_EDIT` → `EXPORT_VIDEO`, with `get_action_schema` for exact params and `search_skills` / `load_skill` for craft playbooks.
`levea-mcp-server` 0.8.15 lists 37 tools, the same on the hosted endpoint and with npx; Levea does not plan edits from a prompt for agents (the old autonomous tools were removed).
<!-- surface:end -->

Plan the edit yourself and drive Levea's direct tools: `search_tools` → `source_map` → `execute_batch` → `render_preview` → `VERIFY_EDIT` → `EXPORT_VIDEO` (the same tools on the MCP server and in the OpenClaw plugin). Call `search_skills` / `load_skill` (`skill_id: "wedding-highlight"` or `"wedding-india"`) for this craft's playbook, `get_action_schema` for exact params, then run the planned canonical actions with `execute_batch` and check them with `render_preview`.

### Example tool input

For "Create a 45-second 9:16 wedding teaser anchored on the vows and first kiss, reframed with force_single_speaker so the wedding party never triggers a split-screen, with a frameless luxury title, a warm golden-hour Kodak 2383 grade, and the acoustic piano ducked under the vows", plan the edit as canonical actions (the vows window comes from `source_map`):

```json
{
  "project_id": "project_example_01",
  "actions": [
    { "action": "SET_SOURCE_RANGE", "params": { "layer_id": "@primary", "source_in": 1820, "source_out": 1865 } },
    { "action": "VERTICAL_REFRAME", "params": { "aspect_ratio": "9:16", "mode": "track_face", "force_single_speaker": true } },
    { "action": "TITLE_CARD", "params": { "template": "full_title", "headline": "Ananya & Rohan", "content_family": "wedding", "with_backdrop": false, "font_family": "Playfair Display", "start_time": 0, "duration_sec": 3 } },
    { "action": "COLOR_GRADE", "params": { "lut": "kodak_2383", "color_preset": "warm", "look_intensity": 0.7 } },
    { "action": "AUTO_DUCK", "params": { "mode": "music_under_speech" } }
  ]
}
```

(An `execute_batch` call; check each action's params with `get_action_schema`.)

## Capabilities

- 9:16 wedding reframing with `force_single_speaker: true` and couple two-shot preservation.
- Chronological ceremony & vows assembly with reaction-first intercutting.
- `luxury_wedding_editorial` frameless serif/script title cards and subtle vow subtitles (`film-subtitle`, `analog`).
- Golden-hour Kodak 2383 color grading (`COLOR_GRADE`) and speech-aware acoustic score ducking (`AUTO_DUCK`) with zero synthetic whoosh SFX.

## Response fields (direct calls)

- `success` (boolean): every step ran (a batch is atomic unless `allow_partial` is set).
- `status` (string): `completed`; `running` (the call outlived the wait and keeps running: follow its `dc_…` `taskId` with `check_task_status`, or resend the identical call, which is never applied twice); or a failure with `failureCode` (`INVALID_PARAMS` lists every bad param before anything runs; `BATCH_STEP_FAILED` names `failedStepIndex`, nothing saved).
- `projectId` (string): the project; pass it as `project_id` on every later call.
- `stepReceipts` (array): one receipt per step, listing `createdLayerIds`.
- `finishingApplied` / `structuralChanges`: what the structural finishing pass (safe zones, timeline reconcile, layout) changed after the steps.
- `jobId` (string, optional): an export still rendering; poll `check_job_status` with `wait: true`.
- `videoUrl` (string, optional): the exported file.

Results are unverified until you look: check them with `render_preview` and `VERIFY_EDIT` before `EXPORT_VIDEO`.
