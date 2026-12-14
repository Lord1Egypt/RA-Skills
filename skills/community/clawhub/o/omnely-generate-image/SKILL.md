---
name: omnely-generate-image
description: Generate and display high-resolution AI images via Omnely MCP.
---

1. Optionally call `enhance_prompt` to enrich short ideas with camera, lighting, and material cues.
2. Choose model: `gpt-image-2-6-sunburst-text-to-image` (5 cr, editorial/text), `nano-banana-3` (8 cr, photoreal), `seedream-5-5-text-to-image` (3 cr, fast), or `flux-kontext-pro` (7 cr, default).
3. Call `generate_image`, poll `get_generation_status` every 8s until `success`, then call `show_generation`.

## Connection

- **MCP Server:** https://mcp.omnely.com/mcp (Streamable HTTP + OAuth 2.1)
- **Setup Guide:** https://omnely.com/connect/mcp
- **Web Docs:** https://omnely.com/skills/generate-image
- **Tools used:** `enhance_prompt`, `list_models`, `generate_image`, `get_generation_status`, `show_generation`
