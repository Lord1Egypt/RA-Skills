---
name: omnely-edit-media
description: Edit existing images or animate stills into video via Omnely MCP reference_image_urls.
---

1. Confirm you have a public HTTPS URL (remote MCP cannot read local disk paths; check `list_assets` for existing Omnely renders).
2. Pass 1–5 URLs in `reference_image_urls` to `generate_image` with `flux-kontext-pro-edit` (7 cr) or `nano-banana-3-edit` (8 cr).
3. Keep instructions delta-only: state what changes and explicitly preserve subject/label identity.
4. Poll `get_generation_status` and call `show_generation`.

## Connection

- **MCP Server:** https://mcp.omnely.com/mcp (Streamable HTTP + OAuth 2.1)
- **Setup Guide:** https://omnely.com/connect/mcp
- **Web Docs:** https://omnely.com/skills/edit-media
- **Tools used:** `list_assets`, `generate_image`, `generate_video`, `get_generation_status`, `show_generation`
