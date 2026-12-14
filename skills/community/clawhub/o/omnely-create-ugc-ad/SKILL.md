---
name: omnely-create-ugc-ad
description: Create a UGC-style video ad via Omnely MCP from a product brief or reference photo.
---

1. Call `get_credits` and `list_characters` to check available credits and reusable @characters.
2. If no opening frame exists, call `generate_image` (model: `nano-banana-3`, 8+ credits) with the product photo in `reference_image_urls`.
3. Poll `get_generation_status` every 8s until `status === "success"`, then call `show_generation`.
4. Pass the approved frame URL in `reference_image_urls` to `generate_video` (use `veo3_fast` at 40 cr or `magi-2` at 16 cr/s with quoted spoken dialogue).
5. Poll `get_generation_status` every 8s and call `show_generation` when complete.

## Connection

- **MCP Server:** https://mcp.omnely.com/mcp (Streamable HTTP + OAuth 2.1)
- **Setup Guide:** https://omnely.com/connect/mcp
- **Web Docs:** https://omnely.com/skills/create-ugc-ad
- **Tools used:** `list_characters`, `enhance_prompt`, `generate_image`, `generate_video`, `get_generation_status`, `show_generation`
