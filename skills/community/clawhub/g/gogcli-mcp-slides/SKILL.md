---
name: gogcli-mcp-slides
description: Use when the user asks to create, edit, read, or export Google Slides presentations. Triggers for requests involving slides, decks, presentations, speaker notes, slide images, markdown-to-slides, presentation templates with placeholder replacement, or exporting to pdf/pptx. Includes auth and Slides tools only.
---

# gogcli-mcp-slides

Extended Google Slides MCP server via [gogcli](https://github.com/openclaw/gogcli) — 57 tools: 8 auth + 7 base Slides (including the `gog_slides_run` escape hatch) + 41 Slides authoring tools + `gog_upload_slots`.

- **Source:** [github.com/chrischall/gogcli-mcp](https://github.com/chrischall/gogcli-mcp)

## Requirements

- [gogcli](https://github.com/openclaw/gogcli) installed and authenticated
- Node.js 22 or later

## Setup

```json
{
  "mcpServers": {
    "gogcli-slides": {
      "command": "npx",
      "args": ["-y", "gogcli-mcp-slides"],
      "env": {
        "GOG_ACCOUNT": "you@gmail.com"
      }
    }
  }
}
```

## Slides Tools

| Tool | What it does |
|------|-------------|
| `gog_slides_export` | Export a presentation to pdf or pptx |
| `gog_slides_info` | Get presentation metadata |
| `gog_slides_create` | Create a new presentation (optionally from a template) |
| `gog_slides_create_from_markdown` | Create a new presentation from markdown |
| `gog_slides_create_from_template` | Create from a template with placeholder replacements |
| `gog_slides_copy` | Copy a presentation |
| `gog_slides_add_slide` | Add a slide from a local image |
| `gog_slides_list_slides` | List slides in a presentation |
| `gog_slides_delete_slide` | Delete a slide |
| `gog_slides_skip_slide` | Skip a slide when presenting (keeps it in the deck) |
| `gog_slides_unskip_slide` | Include a previously skipped slide again |
| `gog_slides_read_slide` | Read the content of a slide |
| `gog_slides_update_notes` | Update speaker notes |
| `gog_slides_paragraph_style` | Set paragraph alignment, direction, indentation and spacing on one element |
| `gog_slides_replace_slide` | Replace the image on an existing slide |

Plus the rest of the authoring tools (see `manifest.json`), 8 auth tools, and `gog_slides_run` for anything not covered.

## Files on a hosted deployment

When this server is hosted (remote), it cannot read paths on your machine. Call
`gog_upload_slots` with `files: [{filename}]`, PUT each file to its `uploadUrl`
with the slot's `curl` command, then pass the returned `blobKeys` to `gog_slides_add_slide`, `gog_slides_insert_image` and `gog_slides_replace_slide` (instead of `image`).
Files up to 25 MiB; each is deleted from the upload store after the call succeeds
and kept if it fails. On a local install, pass a path as before.
