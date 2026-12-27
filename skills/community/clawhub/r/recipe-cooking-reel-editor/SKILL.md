---
name: recipe-cooking-reel-editor
description: "Edit cooking, recipe, food, and restaurant reels (美食 / 菜谱短视频) with overhead working-hands & dish reframing (ActionFraming demo mode), finished-dish visual hooks, step_indicator & checklist callouts, sizzle/pour audio preservation, warm food-pop grading, and word-synced captions."
version: 1.0.6
author: levea_ai
license: MIT
---

# Recipe & Cooking Reel Editor

Turn overhead kitchen footage, pours, sizzles, and finished-dish shots into a 30–60s 9:16 vertical recipe reel that hooks on the finished dish, keeps working hands and bowls centered in the vertical frame, displays readable ingredient quantities and step indicators, preserves natural cooking sound (sizzle, pour, chop), and ends on the bite or plating reveal.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Perplexity, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=recipe-cooking-reel-editor
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`).
  4. Call `source_map` with your `video_url`: it creates a project and returns its project ID (pass it as `project_id` on every later call); `EXPORT_VIDEO` returns the MP4 URL.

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

<!-- surface:start name=skill-surface -->
**On the Levea MCP server** (`https://api.livecore.ai/api/v1/misc/mcp`, or `npx -y levea-mcp-server`): your agent plans the edit and the direct tools run it — `search_tools` → `source_map` → `execute_batch` → `render_preview` (look; fix with another `execute_batch`) → `VERIFY_EDIT` → `EXPORT_VIDEO`, with `get_action_schema` for exact params and `search_skills` / `load_skill` for craft playbooks.
`levea-mcp-server` 0.8.15 lists 37 tools, the same on the hosted endpoint and with npx; Levea does not plan edits from a prompt for agents (the old autonomous tools were removed).
<!-- surface:end -->

Plan the edit yourself and drive Levea's direct tools: `search_tools` → `source_map` → `execute_batch` → `render_preview` → `VERIFY_EDIT` → `EXPORT_VIDEO` (the same tools on the MCP server and in the OpenClaw plugin). Call `search_skills` / `load_skill` (`skill_id: "recipe-video"`) for this craft's playbook, `get_action_schema` for exact params, then run the planned canonical actions with `execute_batch` and check them with `render_preview`.

### Example tool input

For "Cut a fast 35-second 9:16 vertical recipe reel following the working hands and pan, add step_indicator callouts for each cooking step, apply a warm food grade, and add captions clear of the dish", plan the edit as canonical actions:

```json
{
  "project_id": "project_example_01",
  "actions": [
    { "action": "SET_SOURCE_RANGE", "params": { "layer_id": "@primary", "source_in": 0, "source_out": 35, "use_highlight_window": true, "final_duration_max_sec": 35 } },
    { "action": "VERTICAL_REFRAME", "params": { "aspect_ratio": "9:16", "mode": "track_action" } },
    { "action": "TITLE_CARD", "params": { "template": "step_indicator", "headline": "Step 1: Toast the spices", "start_time": 4, "duration_sec": 3 } },
    { "action": "COLOR_GRADE", "params": { "color_preset": "warm", "look_intensity": 0.7 } },
    { "action": "GENERATE_CAPTIONS", "params": { "position": "bottom" } }
  ]
}
```

(An `execute_batch` call; check each action's params with `get_action_schema`.)

## Capabilities

- 9:16 vertical reframing that tracks working hands, bowls, pans, and plated dishes (`ActionFraming` `demo` mode).
- Finished-dish cold open hook selection + chronological step assembly.
- Shot-synced `step_indicator` and `checklist` editorial cards (`TITLE_CARD`).
- Warm food color grading (`COLOR_GRADE`) and speech/foley-aware music ducking (`AUTO_DUCK`).

## Response fields (direct calls)

- `success` (boolean): every step ran (a batch is atomic unless `allow_partial` is set).
- `status` (string): `completed`; `running` (the call outlived the wait and keeps running: follow its `dc_…` `taskId` with `check_task_status`, or resend the identical call, which is never applied twice); or a failure with `failureCode` (`INVALID_PARAMS` lists every bad param before anything runs; `BATCH_STEP_FAILED` names `failedStepIndex`, nothing saved).
- `projectId` (string): the project; pass it as `project_id` on every later call.
- `stepReceipts` (array): one receipt per step, listing `createdLayerIds`.
- `finishingApplied` / `structuralChanges`: what the structural finishing pass (safe zones, timeline reconcile, layout) changed after the steps.
- `jobId` (string, optional): an export still rendering; poll `check_job_status` with `wait: true`.
- `videoUrl` (string, optional): the exported file.

Results are unverified until you look: check them with `render_preview` and `VERIFY_EDIT` before `EXPORT_VIDEO`.
