---
name: ziztu-clip-maker
description: "Clips YouTube, Twitch and Kick streams or long videos into vertical 9:16 Shorts, Reels and TikToks with word-timed captions, hook titles, facecam layouts and campaign rules. Use with Ziztu Clip Maker MCP (https://getziztu.com/mcp/clips) or the web app (https://getziztu.com/clipper)."
license: MIT
compatibility: "Works with any MCP client connected to https://getziztu.com/mcp/clips (OAuth sign-in or Ziztu API key) or in the browser at https://getziztu.com/clipper. Every new account gets its first video free (up to 30 minutes, up to 6 clips, no card), followed by a 7-day free trial with 60 minutes."
metadata:
  version: "1.0.0"
  author: "Ziztu"
  homepage: "https://getziztu.com/clipper"
---

# Ziztu Clip Maker: clip YouTube, Twitch and Kick streams into vertical Shorts

Turn a long YouTube, Twitch or Kick stream or video into vertical 1080x1920 clips with word-timed captions, a hook title, facecam framing and post text with 5 hashtags.

- Web app: [Ziztu Clip Maker](https://getziztu.com/clipper)
- MCP server: `https://getziztu.com/mcp/clips`
- Docs: [Ziztu Clip Maker MCP docs](https://getziztu.com/docs/mcp/clips)
- Free raw clip downloaders: [Ziztu Twitch Clip Downloader](https://getziztu.com/tools/twitch-clip-downloader) and [Ziztu Kick Clip Downloader](https://getziztu.com/tools/kick-clip-downloader)

## Workflow

1. **Probe first (free).** Call `probe_link` with the public YouTube, Twitch or Kick URL to see the title, duration, exact cost in minutes and whether the account has enough minutes.
2. **Narrow long VODs.** For streams over an hour, pick the active segment with `from` and `to` and probe again. It uses fewer minutes and produces stronger clips.
3. **Confirm before spending.** Call `start_clips` with the link, preset (`stream`, `gaming`, `gta6`, `podcast`, etc.), clip length and guidance (what to keep and what to skip). Without `confirm: true`, it spends nothing and returns the exact cost. Ask the user to confirm, then call again with `confirm: true` and `max_minutes`.
4. **Wait for completion.** Poll `job_status` with `wait_seconds` until the run reaches `final`.
5. **Review every clip visually.** Call `list_clips` with `show_pictures` to inspect a frame from each clip. Verify that the hook title matches the actual moment and drop weak clips.
6. **Fix misheard words (free).** Call `edit_words` to fix names, slang or terms in the captions while preserving word-level timing.
7. **Polish layout and campaign rules.** Call `render_clip` (first 10 re-renders per clip are free while cached for 24h) to adjust trim, title, layout (Split, Bubble, Fill, Fit), facecam size, punch-in zooms, 17 caption styles, live chat overlay, or campaign ad cards and name tags. Use `list_looks` and `apply_look` to reuse saved looks.
8. **Export files.** Call `set_campaign_text` if posting to a clipping campaign, then `get_files` to hand over the MP4 files, SRT captions and post text.

## Spend rules and limits

- Every paid step requires `confirm: true` and respects `max_minutes`.
- One link or time range can be up to 10 hours on a Clip Maker plan.
- New accounts get their first video free (up to 30 minutes, up to 6 clips, no card, with a small mark), then a 7-day free trial with 60 minutes and no watermark.
- Ziztu Clip Maker makes the MP4 files, captions and post text. It does not post for you and does not promise views or income.
