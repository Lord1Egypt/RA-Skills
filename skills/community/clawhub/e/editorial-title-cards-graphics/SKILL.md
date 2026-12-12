---
name: editorial-title-cards-graphics
description: "Add broadcast & creator-grade editorial title cards, lower thirds, chapter titles, split titles, quote/stat/step/product callouts, location/map tags, news headlines, and 3D shader titles (TITLE_CARD, 21 editorial templates + 3-Layer Title Intelligence System across 8 genre registers)."
version: 1.0.5
author: levea_ai
license: MIT
---

# Editorial Title Cards, Lower Thirds & 3-Layer Title Intelligence

Design and place broadcast-grade title cards, speaker lower thirds, chapter dividers, split titles, callout badges, and 3D titles using Levea's **3-Layer Title Intelligence System**.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=editorial-title-cards-graphics
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`; set `LEVEA_ENABLE_AUTONOMOUS=1` on the local stdio server to also list `autonomous_edit`).
  4. Describe the edit you want in plain language; the tool returns a project ID and, after export, an MP4 URL.

## When to use

- Adding an opening hook title, documentary chapter card, or split-screen title that adapts to the video's pixel luminance, color palette, and emotional genre.
- Identifying speakers (`speaker_lower_third`, `lower_third`, `voice_badge`), locations (`location_tag`, `map_label`), steps (`step_indicator`), products (`product_callout`), quotes (`quote_callout`), metrics (`stat_callout`, `stat_tag`), or news breaking banners (`news_headline`, `ticker_bar`).
- Creating magazine-grade media lockups (`bracket_word_swap`, `polaroid_frame`, `memory_card`, `knockout_text`, `camera_ui`) or behind-the-subject depth titles (`behind_subject: true`).

## The 3-Layer Title Intelligence System (`TITLE_CARD`)

Every `TITLE_CARD` call automatically runs through three intelligence layers when explicit overrides are omitted:

1. **Layer 1 — Frame Pixel Contrast & Eyedropper Palette:**
   - Measures real frame luminance (`meanY`, `p15Y`, `p85Y`, `stdY`) in the target placement band (`top`, `center`, `bottom`, `lower_third`) and samples the footage's dominant chroma to derive a harmonic complementary/warm-cool accent color.
   - Keeps titles frameless with crisp multi-stop drop shadows over dark/medium footage (`meanY < 0.72`), and adds a translucent glass/scrim backing plate only when bright high-key backgrounds (`meanY >= 0.72`) demand contrast protection.
2. **Layer 2 — 8 Emotional Genre Typography & Motion Registers:**
   - Automatically selects distinct font pairings (`headlineFont` + `sublineFont`), tracking, casing, and entrance choreography (`masked_line_rise`, `track_in`, `scale_settle`, `slide_in`, `fade_in`, `typewriter`, `pop`) across 8 genres:
     - `documentary_historical` (`Cinzel` / `Playfair Display` + `Plus Jakarta Sans`, `track_in`)
     - `cinematic_drama` (`Cormorant Garamond` / `Playfair Display`, `fade_in`)
     - `tech_explainer` (`Space Grotesk` / `Syne` + `JetBrains Mono`, `typewriter` / `masked_line_rise`)
     - `finance_business` (`Fraunces` / `Bodoni Moda` + `DM Sans`, `masked_line_rise`)
     - `podcast_conversational` (`Plus Jakarta Sans` / `Outfit`, `pop`)
     - `sports_fitness` (`Bebas Neue` / `Anton` / `Teko`, `scale_settle`)
     - `lifestyle_vlog_food` (`Fraunces` / `Poppins`, `slide_in`)
     - `luxury_wedding_editorial` (`Cormorant Garamond` / `Cinzel`, `fade_in`)
3. **Layer 3 — 21 Editorial Graphic Templates (`TITLE_CARD`):**

| Tier | `TITLE_CARD` `template` IDs | Purpose |
| :--- | :--- | :--- |
| **P0 Core Editorial (6)** | `speaker_lower_third`, `chapter_title`, `split_title`, `quote_callout`, `stat_callout`, `step_indicator` | Speaker name/role straps with accent rule, full-frame chapter dividers (`CHAPTER 01` kicker + rule + headline), left/right contrasting split titles, editorial pull-quotes, big metric callouts, and numbered recipe/tutorial step badges (`STEP 1`). |
| **P1 Contextual & Commercial (6)** | `product_callout`, `location_tag`, `comparison_title`, `key_takeaway`, `source_citation`, `timeline_marker` | Product spec/price cards (`label` + `headline` + `subline`), GPS pin location pills (`location_tag`), `VS` side-by-side comparison headers (`left_text` vs `right_text`), `KEY TAKEAWAY` summary boxes, `SOURCE:` citations, and `YEAR / ERA` historical timeline markers. |
| **P2 Broadcast & News (3 + 2)** | `warning_callout`, `news_headline`, `map_label`, `ticker_bar`, `voice_badge` | High-contrast alert banners (`warning_callout`), breaking-news lower straps (`news_headline`), geographic coordinate callouts (`map_label`), scrolling news tickers (`ticker_bar`), and live speaker waveform badges (`voice_badge`). |
| **Media-Integrated Lockups (6)** | `bracket_word_swap`, `polaroid_frame`, `memory_card`, `knockout_text`, `sticker_label`, `camera_ui` | Live video/image PIP frames inside opening `( )` brackets, tilted Polaroids, rounded cinema memory cards, video-filled knockout typography (`mask_mode: "fill"`), tilted sticker badges, and camera viewfinder HUDs. |

## Tool interface

Use the registered `ai-video-editor` (OpenClaw plugin) tool, or call `search_skills` / `load_skill` (`skill_id: "vulkan-title-editorial-graphics"`) + `execute_action` / `execute_batch` (`action: "TITLE_CARD"`) for direct canonical control (the MCP server's default). On the MCP server, `autonomous_edit` is listed only when its environment sets `LEVEA_ENABLE_AUTONOMOUS=1`.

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
  "prompt": "Add a documentary chapter_title at 0:00, a speaker_lower_third at 0:03 when the host starts speaking, a stat_callout when the 300% growth metric is mentioned, and a key_takeaway card on the final summary.",
  "project_id": "project_titles_01"
}
```

## Capabilities

- 21 editorial graphic templates + 40 infographic, kinetic-type, and 3D shader title templates (`TITLE_CARD`).
- Frame-contrast & eyedropper palette probing across 8 genre registers.
- Behind-the-subject depth titles (`behind_subject: true`) with automatic AI subject cutout foregrounding.
- Automatic face-avoidance and caption/card Y-collision de-stacking.

## Response fields

- `success` (boolean): True when the edit and verification passed.
- `status` (string): One of `completed`, `waiting`, `awaiting_input`, or `failed`.
- `projectId` (string): Active project identifier for subsequent edits.
- `projectRevision` (number): Committed project revision number.
- `videoUrl` (string, optional): Rendered MP4 download URL when export completes.
- `verificationReport` (object): `status` is `verified`, `rejected`, `unverified`, or `not_applicable`, with each failed check and what repair tried.
- `qualityNotes` (array, optional): Advisory notes about the result.
- `jobId` (string, optional): Async render job identifier for status polling via `check_job_status`.
