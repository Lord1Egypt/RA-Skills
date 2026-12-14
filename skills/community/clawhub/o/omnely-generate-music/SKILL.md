---
name: omnely-generate-music
description: Design soundtracks and synchronized audio-video scenes with Omnely.
---

1. Extract genre, BPM, instrumentation, vocal/instrumental preference, and mood.
2. Output a clean production prompt ready for Omnely Audio Studio (`suno/music` at 15 cr, `lyria-3-pro` at 26 cr, or `elevenlabs/sfx-v3` at 3 cr).
3. If the user wants video with baked-in ambient music & SFX directly in chat, run `generate_video` on `magi-2` or `veo3_fast` with explicit audio cues.

## Connection

- **MCP Server:** https://mcp.omnely.com/mcp (Streamable HTTP + OAuth 2.1)
- **Setup Guide:** https://omnely.com/connect/mcp
- **Web Docs:** https://omnely.com/skills/generate-music
- **Tools used:** `enhance_prompt`, `generate_video`, `get_generation_status`, `show_generation`
