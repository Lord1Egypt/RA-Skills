---
name: omnely-create-reels
description: Generate vertical 9:16 TikTok, Reels, and YouTube Shorts clips using Omnely MCP.
---

1. Break the concept into Hook (0–3s), Proof/Body (3–8s), and Payoff.
2. Enforce vertical 9:16 composition and mobile-readable subject framing in prompts.
3. Generate each cut with `veo-3.1-fast` (40 cr), `wan-4-preview` (from 18 cr), or `seedance-2.5` (from 77 cr).
4. Poll `get_generation_status` and call `show_generation` for each clip.

## Connection

- **MCP Server:** https://mcp.omnely.com/mcp (Streamable HTTP + OAuth 2.1)
- **Setup Guide:** https://omnely.com/connect/mcp
- **Web Docs:** https://omnely.com/skills/create-reels
- **Tools used:** `enhance_prompt`, `generate_video`, `get_generation_status`, `show_generation`
