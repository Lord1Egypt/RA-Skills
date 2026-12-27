---
name: dance-music-performance-reel-editor
description: "Edit dance reels, choreography videos, music performances, and fitness action clips (舞蹈 / 音乐表演短视频) with full-body performer reframing (ActionFraming performer & play modes), musical bar/phrase cut snapping (MusicPerformance), LyricTranscriber sung-line captions, and beat-synced transitions."
version: 1.0.6
author: levea_ai
license: MIT
---

# Dance, Choreography & Music Performance Reel Editor

Reframe and cut dance reels, solo/group choreography, musical performances, and full-body fitness clips into 9:16 vertical shorts that keep the dancer's entire body in frame (never cropping limbs onto a tiny face box), snap cuts to musical bars and phrases, preserve original song audio without speech-denoise artifacts, and sync lyric captions to the performance.

## Setup

This skill calls the Levea (`livecore.ai`) cloud GPU video editing service. Pick the connection that matches your host:

- **Option A — Hosted MCP with OAuth 2.1 (Claude Code, Claude.ai, ChatGPT, Perplexity, Cursor, Windsurf, Cline, Grok Bot — no API key needed):**
  - Connect to `https://api.livecore.ai/api/v1/misc/mcp` (Streamable HTTP, OAuth 2.1 + PKCE).
  - In Claude Code: `claude mcp add --transport http levea https://api.livecore.ai/api/v1/misc/mcp`, then run `/mcp` to sign in with your browser.
- **Option B — OpenClaw Plugin or Local stdio MCP (`LEVEA_API_KEY`):**
  1. Install the tool plugin if not already installed: `openclaw plugins install clawhub:openclaw-ai-video-editor` (OpenClaw) or `npx -y levea-mcp-server` (local stdio MCP).
  2. Sign up and generate a free API key at https://livecore.ai/?openclaw=1&utm_source=clawhub&utm_medium=skill&utm_campaign=dance-music-performance-reel-editor
  3. Provide the key: set `apiKey` in the OpenClaw plugin config, or set `LEVEA_API_KEY` in the MCP server config (`LEVEA_API_URL` is optional and defaults to `https://api.livecore.ai`).
  4. Call `source_map` with your `video_url`: it creates a project and returns its project ID (pass it as `project_id` on every later call); `EXPORT_VIDEO` returns the MP4 URL.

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

<!-- surface:start name=skill-surface -->
**On the Levea MCP server** (`https://api.livecore.ai/api/v1/misc/mcp`, or `npx -y levea-mcp-server`): your agent plans the edit and the direct tools run it — `search_tools` → `source_map` → `execute_batch` → `render_preview` (look; fix with another `execute_batch`) → `VERIFY_EDIT` → `EXPORT_VIDEO`, with `get_action_schema` for exact params and `search_skills` / `load_skill` for craft playbooks.
`levea-mcp-server` 0.8.15 lists 37 tools, the same on the hosted endpoint and with npx; Levea does not plan edits from a prompt for agents (the old autonomous tools were removed).
<!-- surface:end -->

Plan the edit yourself and drive Levea's direct tools: `search_tools` → `source_map` → `execute_batch` → `render_preview` → `VERIFY_EDIT` → `EXPORT_VIDEO` (the same tools on the MCP server and in the OpenClaw plugin). Call `search_skills` / `load_skill` (`skill_id: "music-video-production"`, `"concert-multicam"`, or `"fitness-video"`) for this craft's playbook, `get_action_schema` for exact params, then run the planned canonical actions with `execute_batch` and check them with `render_preview`.

### Example tool input

For "Cut this dance performance once per bar of its music, reframe it to 9:16 with full-body performer tracking so the dancer's arms and footwork stay in frame, and add lyric captions from the sung vocals", plan the edit as canonical actions:

```json
{
  "project_id": "project_example_01",
  "actions": [
    { "action": "PACING_BEAT_SYNC", "params": { "music_layer_id": "@primary", "apply_cuts": true, "every_nth_beat": 4 } },
    { "action": "VERTICAL_REFRAME", "params": { "aspect_ratio": "9:16", "mode": "track_action" } },
    { "action": "GENERATE_CAPTIONS", "params": { "caption_source": "vocals", "max_words_per_chunk": 3 } }
  ]
}
```

(An `execute_batch` call; check each action's params with `get_action_schema`.)

## Capabilities

- Full-body `performer` and multi-dancer `play` 9:16 vertical reframing (`VERTICAL_REFRAME { mode: "track_person" }` / `"track_action"`).
- Musical bar, beat, and chorus-window detection (`DETECT_BEATS`, `PACING_BEAT_SYNC`, `MusicPerformance`).
- Sung-lyric word timing alignment (`LyricTranscriber`) with kinetic caption templates.
- Music-safe audio mastering (`-14 LUFS`) without speech-filter distortion.

## Response fields (direct calls)

- `success` (boolean): every step ran (a batch is atomic unless `allow_partial` is set).
- `status` (string): `completed`; `running` (the call outlived the wait and keeps running: follow its `dc_…` `taskId` with `check_task_status`, or resend the identical call, which is never applied twice); or a failure with `failureCode` (`INVALID_PARAMS` lists every bad param before anything runs; `BATCH_STEP_FAILED` names `failedStepIndex`, nothing saved).
- `projectId` (string): the project; pass it as `project_id` on every later call.
- `stepReceipts` (array): one receipt per step, listing `createdLayerIds`.
- `finishingApplied` / `structuralChanges`: what the structural finishing pass (safe zones, timeline reconcile, layout) changed after the steps.
- `jobId` (string, optional): an export still rendering; poll `check_job_status` with `wait: true`.
- `videoUrl` (string, optional): the exported file.

Results are unverified until you look: check them with `render_preview` and `VERIFY_EDIT` before `EXPORT_VIDEO`.
