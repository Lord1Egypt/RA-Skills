---
name: omnely-consistent-character
description: Generate consistent multi-scene character images and videos using Omnely MCP references.
---

1. Call `list_characters` first to locate the user's saved @character reference URLs (or inspect `list_assets`).
2. Always pass the anchor portrait URL inside `reference_image_urls` on every `generate_image` call (`nano-banana-3` or `flux-kontext-pro-edit`).
3. Keep clothing, hair, and lighting cues explicit across shots.
4. For motion, pass the approved scene frame to `generate_video` using `seedance-2.5` or `magi-2`.
5. Poll `get_generation_status` every 8s and call `show_generation`.

## Connection

- **MCP Server:** https://mcp.omnely.com/mcp (Streamable HTTP + OAuth 2.1)
- **Setup Guide:** https://omnely.com/connect/mcp
- **Web Docs:** https://omnely.com/skills/consistent-character
- **Tools used:** `list_characters`, `list_assets`, `generate_image`, `generate_video`, `get_generation_status`, `show_generation`
