---
name: dance-music-performance-reel-editor
description: "Edit dance reels, choreography videos, music performances, and fitness action clips (舞蹈 / 音乐表演短视频) with full-body performer reframing (ActionFraming performer & play modes), musical bar/phrase cut snapping (MusicPerformance), LyricTranscriber sung-line captions, and beat-synced transitions."
version: 1.0.5
author: levea_ai
license: MIT
---

# Dance, Choreography & Music Performance Reel Editor

Reframe and cut dance reels, solo/group choreography, musical performances, and full-body fitness clips into 9:16 vertical shorts that keep the dancer's entire body in frame (never cropping limbs onto a tiny face box), snap cuts to musical bars and phrases, preserve original song audio without speech-denoise artifacts, and sync lyric captions to the performance.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=dance-music-performance-reel-editor
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`; set `LEVEA_ENABLE_AUTONOMOUS=1` on the local stdio server to also list `autonomous_edit`).
  4. Describe the edit you want in plain language; the tool returns a project ID and, after export, an MP4 URL.

## When to use

- Reframing 16:9 dance choreography, music covers, stage performances, or full-body athletic workouts into 9:16 vertical Reels, TikToks, or Shorts.
- Cutting on musical beats, downbeats, and chorus drops (`PACING_BEAT_SYNC` / `MusicPerformance`) without slicing mid-phrase or adding an unwanted generated music bed over a song.
- Generating word-timed lyric captions (`LyricTranscriber`) on sung performances.

## How Levea Reframes & Cuts Dance & Music Performance Reels

1. **Full-Body Performer & Group Choreography Reframing (`ActionFraming` `performer` & `play` modes):**
   - A standard face tracker zooms into a dancer's small face (`< 12%` of frame height) and cuts off their arms, legs, and footwork.
   - When `ActionFraming` detects a full-body subject (`body height >= 30%`, standing aspect `>= 1.3`, with face `< 12%` or unseen), it classifies the shot as `kind: "performer"` (`VERTICAL_REFRAME { mode: "track_person" }` or `"track_action"`).
   - The camera follows the **full-body bounding box** on a critically damped forward-backward zero-lag trajectory with velocity lead-room toward the dancer's movement, and `planWideActionFit` automatically drops zoom push-ins when choreography spans wider than a tight crop.
   - For group choreography (`>= 3` full-body dancers moving simultaneously, `kind: "play"`), the crop tracks the optical-flow motion center or densest dancer cluster so the formation stays framed.
2. **Musical Bar/Phrase Cut Snapping & Audio Protection (`MusicPerformance` + `SongStructure`):**
   - Detects when the source audio is a musical performance (`SourceMusicGuard`) and snaps cut boundaries to musical bar and phrase edges (`snapSongEdge`), selecting the highest-energy chorus window (`selectSongWindow`).
   - Skips speech high-pass/denoise filters that would thin out music and blocks adding a competing background music track over a performance clip.
3. **Multimodal Sung-Lyric Transcription (`LyricTranscriber`):**
   - Aligns sung lyrics word-by-word (`start_time` / `end_time`) against ASR anchors so kinetic lyric captions (`GENERATE_CAPTIONS`) land on the exact sung beat.

## Tool interface

Use the registered `ai-video-editor` (OpenClaw plugin) tool, or call `search_skills` / `load_skill` (`skill_id: "music-video-production"`, `"concert-multicam"`, or `"fitness-video"`) + `execute_action` / `execute_batch` for direct canonical control (the MCP server's default). On the MCP server, `autonomous_edit` is listed only when its environment sets `LEVEA_ENABLE_AUTONOMOUS=1`.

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
  "prompt": "Reframe this dance performance to 9:16 vertical using full-body performer tracking so the dancer's arms and footwork stay in frame, cut on the chorus downbeats, and add beat-synced lyric captions.",
  "project_id": "project_dance_01"
}
```

## Capabilities

- Full-body `performer` and multi-dancer `play` 9:16 vertical reframing (`VERTICAL_REFRAME { mode: "track_person" }` / `"track_action"`).
- Musical bar, beat, and chorus-window detection (`DETECT_BEATS`, `PACING_BEAT_SYNC`, `MusicPerformance`).
- Sung-lyric word timing alignment (`LyricTranscriber`) with 219 kinetic caption templates.
- Music-safe audio mastering (`-14 LUFS`) without speech-filter distortion.

## Response fields

- `success` (boolean): True when the edit and verification passed.
- `status` (string): One of `completed`, `waiting`, `awaiting_input`, or `failed`.
- `projectId` (string): Active project identifier for subsequent edits.
- `projectRevision` (number): Committed project revision number.
- `videoUrl` (string, optional): Rendered MP4 download URL when export completes.
- `verificationReport` (object): `status` is `verified`, `rejected`, `unverified`, or `not_applicable`, with each failed check and what repair tried.
- `qualityNotes` (array, optional): Advisory notes about the result.
- `jobId` (string, optional): Async render job identifier for status polling via `check_job_status`.
