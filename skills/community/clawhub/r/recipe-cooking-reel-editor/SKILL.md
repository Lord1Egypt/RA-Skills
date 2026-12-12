---
name: recipe-cooking-reel-editor
description: "Edit cooking, recipe, food, and restaurant reels (美食 / 菜谱短视频) with overhead working-hands & dish reframing (ActionFraming demo mode), finished-dish visual hooks, step_indicator & checklist callouts, sizzle/pour audio preservation, warm food-pop grading, and word-synced captions."
version: 1.0.5
author: levea_ai
license: MIT
---

# Recipe & Cooking Reel Editor

Turn overhead kitchen footage, pours, sizzles, and finished-dish shots into a 30–60s 9:16 vertical recipe reel that hooks on the finished dish, keeps working hands and bowls centered in the vertical frame, displays readable ingredient quantities and step indicators, preserves natural cooking sound (sizzle, pour, chop), and ends on the bite or plating reveal.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=recipe-cooking-reel-editor
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`; set `LEVEA_ENABLE_AUTONOMOUS=1` on the local stdio server to also list `autonomous_edit`).
  4. Describe the edit you want in plain language; the tool returns a project ID and, after export, an MP4 URL.

## When to use

- Turning horizontal 16:9 or raw kitchen/overhead cooking clips into a 9:16 TikTok, Reels, or Shorts recipe video.
- Reframing overhead cooking shots where there is no talking face so the camera follows the cook's working hands, pan, bowl, and plated dish without chasing arms or elbows.
- Adding consistent step callouts (`step_indicator`), ingredient checklists (`checklist`), warm appetite-enhancing color grading, and captions clear of the food.

## How Levea Reframes & Cuts Cooking Reels

1. **Overhead Hands & Dish Reframing (`ActionFraming` `demo` mode):**
   - Overhead cooking shots have no talking face (or only arms seen from above, aspect `< 1.3`).
   - `VERTICAL_REFRAME` (`mode: "auto"` or `"track_action"`) runs open-vocabulary detection at 3 fps on **working hands + the bowl, pan, cutting board, or plated dish** (`demo` and `screens` boxes).
   - Overhead arms (`aspect < 1.3`) are rejected from `performer` so the 9:16 crop stays locked on the culinary action rather than drifting onto an arm.
2. **Finished-Dish Visual Hook (`VisualHook`):**
   - Opens the first 1.5–3s on the finished dish (cheese pull, pour, steam, cut-through) before cutting into the chronological preparation steps.
3. **Uniform Step & Ingredient Callouts (`TITLE_CARD` + `LabelShotSync`):**
   - Uses `TITLE_CARD` (`template: "step_indicator"`, `"checklist"`, or `"stat_tag"`) synchronized to the exact shot where each ingredient or step is shown (`LabelShotSync`), placed in safe margins so text never covers the dish.
4. **Sizzle & Pour Audio + Warm Food Grade:**
   - Preserves natural cooking foley (sizzle, chop, pour) while ducking upbeat background music (`AUTO_DUCK`) under speech/action, paired with a warm appetite grade (`COLOR_GRADE { color_preset: "warm", saturation: 1.08, contrast: 1.06 }`).

## Tool interface

Use the registered `ai-video-editor` (OpenClaw plugin) tool, or call `search_skills` / `load_skill` (`skill_id: "recipe-video"`) + `execute_action` / `execute_batch` for direct canonical control (the MCP server's default). On the MCP server, `autonomous_edit` is listed only when its environment sets `LEVEA_ENABLE_AUTONOMOUS=1`.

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
  "prompt": "Hook with the finished dish in the first 2 seconds, cut a fast 35-second 9:16 vertical recipe reel following the working hands and pan, add step_indicator callouts for each cooking step, apply a warm food grade, and add captions clear of the dish.",
  "project_id": "project_recipe_01"
}
```

## Capabilities

- 9:16 vertical reframing that tracks working hands, bowls, pans, and plated dishes (`ActionFraming` `demo` mode).
- Finished-dish cold open hook selection + chronological step assembly.
- Shot-synced `step_indicator` and `checklist` editorial cards (`TITLE_CARD`).
- Warm food color grading (`COLOR_GRADE`) and speech/foley-aware music ducking (`AUTO_DUCK`).

## Response fields

- `success` (boolean): True when the edit and verification passed.
- `status` (string): One of `completed`, `waiting`, `awaiting_input`, or `failed`.
- `projectId` (string): Active project identifier for subsequent edits.
- `projectRevision` (number): Committed project revision number.
- `videoUrl` (string, optional): Rendered MP4 download URL when export completes.
- `verificationReport` (object): `status` is `verified`, `rejected`, `unverified`, or `not_applicable`, with each failed check and what repair tried.
- `qualityNotes` (array, optional): Advisory notes about the result.
- `jobId` (string, optional): Async render job identifier for status polling via `check_job_status`.
