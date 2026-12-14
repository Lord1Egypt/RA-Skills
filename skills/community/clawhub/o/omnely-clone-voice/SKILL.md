---
name: omnely-clone-voice
description: Write timed narration scripts and pair native dialogue video (MCP) with Omnely Voice Clone (Audio Studio).
---

1. Calculate word count to fit target clip duration (~2.5 words per second).
2. If in-scene spoken audio is needed directly in MCP, wrap exact spoken lines in quotes inside a `veo3_fast` or `magi-2` `generate_video` call.
3. For exact cloned brand voices, output the clean voiceover script + settings for Omnely Audio Studio (`elevenlabs/voice-clone` at 5 cr or `elevenlabs/v4` at 25 cr).

## Connection

- **MCP Server:** https://mcp.omnely.com/mcp (Streamable HTTP + OAuth 2.1)
- **Setup Guide:** https://omnely.com/connect/mcp
- **Web Docs:** https://omnely.com/skills/clone-voice
- **Tools used:** `enhance_prompt`, `generate_video`, `get_generation_status`, `show_generation`
