---
name: deck-from-outline
description: "Builds a real PowerPoint (.pptx) deck from an outline, notes or a document, with a theme, charts, tables and speaker notes, and edits an existing deck. Use when the user asks for slides, a deck, a pitch or a presentation as a file."
license: MIT
compatibility: Needs network access and a host that can connect a remote MCP server (Claude Code, Codex, Cursor and others).
metadata:
  author: morigraph
  mcp-server: https://morigraph.com/mcp
---

# Deck from an outline

## Connect morigraph first

This skill runs on the morigraph MCP server at `https://morigraph.com/mcp`. If its tools (for example `morigraph:deck_edit`) are not available, connect it, then continue. Tools are written here as `morigraph:<tool>`; your host may show them under a slightly different prefix.

- Claude Code: `claude mcp add --transport http --scope user morigraph https://morigraph.com/mcp`
- Codex: `codex mcp add morigraph --url https://morigraph.com/mcp`
- Cursor: add `{"mcpServers":{"morigraph":{"url":"https://morigraph.com/mcp"}}}` to `~/.cursor/mcp.json`
- Any other host: add a remote (streamable HTTP) MCP server with that URL. Steps per app: https://morigraph.com/connect/?ref=skills

Only connect it when the user asks for this task or agrees. Never ask the user for a password or token: sign-in happens in their browser.

Deck building is free but needs a free morigraph account, because the .pptx is saved to the user's Files. The first call opens a browser sign-in; if none appears, send the user to https://morigraph.com/connect/?ref=skills

## Steps

1. Settle the outline before building. Each slide gets a title that states its point and at most a few short bullets. If the user gave raw notes, propose the outline in chat and get a yes; a rebuilt deck costs more time than a corrected outline.
2. Call `morigraph:deck_edit` with a `request_key` (a stable unique string for this request; letters, digits and `_ . : -` only), a `title`, and the `outline`. The outline is Markdown: each heading becomes a slide and the list items under it become its bullets. Add `subtitle` if wanted, and `theme` if the user has a preference (call with `help` set to "theme" to see the theme names). Set `pdf` when they also want a PDF.
3. The call returns a job. Poll it with `morigraph:jobs_get` until it finishes. Reuse the same `request_key` if you must retry; never submit the same deck under a new key because a reply was slow.
4. Show the slide preview image and tell the user the deck is in their Files. Create a public link with `morigraph:files_link` only if they need to send it to someone outside the workspace, and say that the link is public.
5. For changes, call `morigraph:deck_edit` again with a new `request_key` and `source` set to the saved deck (`file_id` and `revision` from the job result). The saved deck is not changed: each edit produces a new file. For anything beyond outline, theme and notes (charts, tables, placing saved images), call `morigraph:deck_edit` with `help` and a keyword first to get the exact command, then pass it in `commands`.

## Rules

- Do not invent numbers for charts or tables. Use the user's data, or ask.
- Images in a deck must be files already saved in the user's Files (`assets`); do not reference images that do not exist.
- If the job fails, report the error text; do not say a deck was made.
