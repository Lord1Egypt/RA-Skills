---
name: wedding-highlight-reel-editor
description: "Edit wedding highlights, ceremony vows, and 9:16 vertical wedding teasers (婚礼视频剪辑) with couple two-shot & single-speaker lock reframing (force_single_speaker), chronological vows/kiss continuity, reaction-first intercutting, frameless luxury wedding typography, Kodak 2383 golden-hour grading, and restrained dissolve grammar."
version: 1.0.5
author: levea_ai
license: MIT
---

# Wedding Highlight & Teaser Reel Editor

Turn wedding ceremony footage, vows, speeches, and celebration clips into a 30–60s 9:16 vertical wedding teaser or a 16:9 / 2.39:1 widescreen highlight film with vows as the narrative spine, reaction intercutting, frameless luxury typography, and golden-hour color grading.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=wedding-highlight-reel-editor
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`; set `LEVEA_ENABLE_AUTONOMOUS=1` on the local stdio server to also list `autonomous_edit`).
  4. Describe the edit you want in plain language; the tool returns a project ID and, after export, an MP4 URL.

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

Use the registered `ai-video-editor` (OpenClaw plugin) tool, or call `search_skills` / `load_skill` (`skill_id: "wedding-highlight"` or `"wedding-india"`) + `execute_action` / `execute_batch` for direct canonical control (the MCP server's default). On the MCP server, `autonomous_edit` is listed only when its environment sets `LEVEA_ENABLE_AUTONOMOUS=1`.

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
  "prompt": "Create a 45-second 9:16 vertical wedding teaser anchored on the vows and first kiss, reframe with force_single_speaker so wedding party members in the background never trigger a split-screen, add a frameless luxury wedding title card, apply a warm golden-hour Kodak 2383 grade, and duck acoustic piano music under the vows.",
  "project_id": "project_wedding_01"
}
```

## Capabilities

- 9:16 wedding reframing with `force_single_speaker: true` and couple two-shot preservation.
- Chronological ceremony & vows assembly with reaction-first intercutting.
- `luxury_wedding_editorial` frameless serif/script title cards and subtle vow subtitles (`film-subtitle`, `analog`).
- Golden-hour Kodak 2383 color grading (`COLOR_GRADE`) and speech-aware acoustic score ducking (`AUTO_DUCK`) with zero synthetic whoosh SFX.

## Response fields

- `success` (boolean): True when the edit and verification passed.
- `status` (string): One of `completed`, `waiting`, `awaiting_input`, or `failed`.
- `projectId` (string): Active project identifier for subsequent edits.
- `projectRevision` (number): Committed project revision number.
- `videoUrl` (string, optional): Rendered MP4 download URL when export completes.
- `verificationReport` (object): `status` is `verified`, `rejected`, `unverified`, or `not_applicable`, with each failed check and what repair tried.
- `qualityNotes` (array, optional): Advisory notes about the result.
- `jobId` (string, optional): Async render job identifier for status polling via `check_job_status`.
