---
name: lyricvideo-ai
description: Convert and offset timed song lyrics across LRC, SRT, WebVTT, and karaoke ASS formats, strip [Verse]/[Chorus] prompt tags from AI-generated songs, and configure 16:9, 9:16, or 8-second loop presets for LyricVideo AI. Use whenever a musician or creator needs synced lyric subtitles, karaoke syllable sweep files, or browser lyric video export presets.
---

# LyricVideo AI Skill

Use the remote Streamable HTTP MCP server at `https://lyricvideoai.com/mcp` (no API key or login required) or open the matching browser presets directly:

1. Full-song word-synced studio: [lyric video maker](https://lyricvideoai.com/)
2. Prompt-aligned AI vocal tracks: [Suno video maker](https://lyricvideoai.com/suno-lyric-video-maker)
3. 9:16 vertical 8-second loops: [Spotify Canvas maker](https://lyricvideoai.com/spotify-canvas-maker)

## Tools

- `convert_synced_lyrics`: Converts timed `.LRC`, `.SRT`, `.VTT`, or plain song lyrics into word-synced `.LRC`, `.SRT`, `.VTT`, and SubStation Alpha (`.ASS`) karaoke files with optional `offset_ms` adjustment and `16:9` / `9:16` / `1:1` phrase wrapping.
- `prepare_song_lyrics_for_sync`: Strips section headers like `[Verse 1]` or `[Chorus]`, calculates word-per-second vocal density, and returns a pre-configured studio URL.
- `recommend_lyric_video_preset`: Recommends aspect ratio, frame rate, motion template, and safe-zone settings for YouTube, Shorts/Reels/TikTok, karaoke sing-alongs, and audio spectrum visualizers.
