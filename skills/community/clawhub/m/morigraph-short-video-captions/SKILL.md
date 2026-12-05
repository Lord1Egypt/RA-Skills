---
name: short-video-captions
description: "Makes a vertical short-form video (Reel, TikTok, Short) from existing clips: trims and joins them, burns in captions or a one-line hook, adds a soundtrack or narration, and exports 9:16. Use when the user has video clips and wants a captioned social video."
license: MIT
compatibility: Needs network access and a host that can connect a remote MCP server (Claude Code, Codex, Cursor and others).
metadata:
  author: morigraph
  mcp-server: https://morigraph.com/mcp
---

# Short-form video with captions

## Connect morigraph first

This skill runs on the morigraph MCP server at `https://morigraph.com/mcp`. If its tools (for example `morigraph:video_edit`) are not available, connect it, then continue. Tools are written here as `morigraph:<tool>`; your host may show them under a slightly different prefix.

- Claude Code: `claude mcp add --transport http --scope user morigraph https://morigraph.com/mcp`
- Codex: `codex mcp add morigraph --url https://morigraph.com/mcp`
- Cursor: add `{"mcpServers":{"morigraph":{"url":"https://morigraph.com/mcp"}}}` to `~/.cursor/mcp.json`
- Any other host: add a remote (streamable HTTP) MCP server with that URL. Steps per app: https://morigraph.com/connect/?ref=skills

Only connect it when the user asks for this task or agrees. Never ask the user for a password or token: sign-in happens in their browser.

This needs a free morigraph account, because clips and exports live in the user's Files. The first call opens a browser sign-in; if none appears, send the user to https://morigraph.com/connect/?ref=skills

## Steps

1. Get the clips into Files. Upload local video with `morigraph:files_upload` (up to 100 MB per file). Never invent bytes; if you cannot read a file, ask the user to upload it in the morigraph dashboard.
2. Agree the text before rendering. For a hook-style video, one short line that stays on screen works better than a paragraph. For speech, get the words: `morigraph:audio_transcribe` can transcribe the clip, and the user should check names and numbers.
3. Call `morigraph:video_edit` with:
   - `request_key`: a stable unique string for this edit (letters, digits and `_ . : -` only).
   - `clips`: each with the file, its revision, and `start` / `end` in seconds. Repeat a clip to loop it.
   - `captions`: timed plain text in output seconds. `caption_style` is `subtitle` for spoken lines or `essay` for one static outlined block below the face.
   - `width` 1080 and `height` 1920 for 9:16, `fps` 30 unless the source differs.
   - Optional: `soundtrack` (a saved audio or video file whose audio is reused) or `narration`, not both; `mute_source` to drop the clips' own sound; `reframe` to zoom on the subject.
4. Poll the job with `morigraph:jobs_get` until it finishes. Editing is free, up to two minutes at 1080p.
5. Show the result and ask the user to watch it with sound on: you cannot hear the mix or judge the timing by ear.
6. To post it, the user needs a link or a connected account. `morigraph:files_link` makes a public link (say it is public). Publish to a social account only when the user explicitly says to post that exact video.

## Rules

- `morigraph:video_edit` edits footage the user already has; it does not create new footage. Generating clips (`morigraph:video_gen`) costs credits, so name the cost and get a yes first.
- Use only clips, music and faces the user has the right to use. Do not copy another creator's video or likeness.
- Reuse the same `request_key` on a retry; never resubmit a slow or uncertain job under a new key.
- If a job fails, show the error; do not say a video was made.
