---
name: sfxmint-video-foley
description: "Score code-driven videos, motion graphics, and AI shorts (Remotion, Motion Canvas, FFmpeg, OpenClaw) using SFXMint CC0 sound effects, seamless BGM, exact peak_ms frame alignment, and optional AI voice/foley."
metadata:
  ohmygame-title: SFXMint Video & Motion Foley
  ohmygame-title-zh-CN: SFXMint 视频与动效卡点配音
  ohmygame-description-zh-CN: 为 Remotion、FFmpeg 与 AI 短视频精准卡点配音效和 BGM：利用 SFXMint 去静音素材与 peak_ms/LUFS 声学数据自动对齐转场与落点。
  ohmygame-categories: assets feel
---

# SFXMint Video & Motion Foley

Score programmatic videos, UI launch reels, and AI shorts cleanly using measured acoustics metadata (`peak_ms`, `onset_ms`, `peak_dbfs`, `rms_dbfs`) from [SFXMint](https://sfxmint.com).

## Live discovery (keyless)

- **Remote MCP**: `https://sfxmint.com/mcp`
- **Thin CLI**: `npx sfxmint call search_sounds '{"query":"air whoosh","max_duration_ms":1200}'`
- **REST API**:
  - SFX: `GET https://sfxmint.com/api/v1/search?q=air+whoosh&response=structured&via=skill`
  - BGM: `GET https://sfxmint.com/api/v1/music?q=upbeat+tech&loop_only=true&via=skill`

Downloads and AI voice/BGM/video foley use an SFXMint API key from `https://sfxmint.com/dashboard/keys` (`Authorization: Bearer sfx_live_...`). Ask the user before calling paid AI generation tools and relay any `pay_url`/`buy_url` verbatim.

## Frame-accurate scoring rules

1. **Drive timing from code constants**: compute cue frames from the exact animation frame constants (`HIT_FRAME`, `CARD_AT(i)`), never by eyeballing rendered video.
2. **Align the peak, not frame 0**: start each whoosh, riser, or hit early so its loudest moment lands on the visual impact:
   ```ts
   const startFrame = hitFrame - Math.round((acoustics.peak_ms / 1000) * FPS);
   ```
   Use `acoustics.peak_ms` (which includes leading silence) and prefer `?trim=1` WAV files so MP3 encoder padding never shifts sync.
3. **Accent key beats only**: sound cuts, reveals, landings, and metric milestones — not every subtle tween. For fast staggers, compare one grouped swoosh against per-item clicks.
4. **Balance levels and prevent clipping**:
   - Keep BGM at `-18` to `-22 dB` relative to voiceover / foreground hits.
   - Use `acoustics.rms_dbfs` / `peak_dbfs` to set per-cue volume.
   - After rendering, verify headroom with `ffmpeg -i out.mp4 -af volumedetect -f null -` and reduce gain if `max_volume` exceeds `-1 dB`.
5. **Deliver a cue sheet**: return the rendered video with a compact table of `(event, frame, slug, peak_ms, volume)` plus any gaps.
