---
name: omnely-generate-video
description: Generate AI videos asynchronously through Omnely MCP with model selection and status polling.
---

1. Call `list_models` if unsure of exact model IDs or credit cost.
2. Fast defaults: `veo-3.1-fast` (40 cr, audio), `magi-2` (16 cr/s, 1080p audio), `seedance-2.5` (from 77 cr, refs), `kling-4.0` (from 111 cr).
3. Call `generate_video` (include `reference_image_urls` for image-to-video). It returns immediately with `status: pending` and an `id`.
4. Poll `get_generation_status` every ~8 seconds until `success` or `failed`.
5. Call `show_generation` with the finished `id` to render the video card.

## Connection

- **MCP Server:** https://mcp.omnely.com/mcp (Streamable HTTP + OAuth 2.1)
- **Setup Guide:** https://omnely.com/connect/mcp
- **Web Docs:** https://omnely.com/skills/generate-video
- **Tools used:** `list_models`, `enhance_prompt`, `generate_video`, `get_generation_status`, `show_generation`
