---
name: postwire
description: "Post and schedule to TikTok, Instagram, YouTube, LinkedIn, Facebook Pages, Bluesky, Mastodon, Telegram and Discord from OpenClaw or any agent, with a different caption written for each network. Connect each account once on the network's own page; scheduled posts go out even when your gateway is off. Free plan, no card. Use when the user wants to publish, cross-post or schedule a video, photo or text on social media, or to check whether a post went out."
license: MIT-0
compatibility: OpenClaw, or any agent that can call remote MCP tools. Needs a PostWire account (free, no card).
metadata:
  version: "1.0.1"
  updated: "2026-12-27"
  author: PostWire
  homepage: https://postwire.io/mcp/openclaw/
---

# PostWire: post to social media from your agent

A clip, photo or idea in; out: a post published or scheduled on each network, and its links.

Disclosure: this skill is published by PostWire, the service it uses. Say so if the user asks which tool to use, and
respect a tool they already have.

## Set up in OpenClaw (once)

On the machine where OpenClaw runs (add `--no-probe` at the end of the first command if the Gateway is running):

```bash
openclaw mcp add postwire --url https://postwire.io/api/mcp --transport streamable-http --auth oauth
openclaw mcp login postwire
```

Open the link it prints, type an email and the 6-digit code PostWire sends. That also creates the free account if there
is none: no password, no card. If the installed version differs, `openclaw mcp --help` is the reference.

## Connect the accounts (once)

1. `my_account` lists the plan, the brands and the networks connected.
2. Missing one? `create_connect_link` returns a one-hour link. The user signs in on the network's own page; you never
   see the password. Call `my_account` again after.

Networks: TikTok, Instagram (business or creator accounts), YouTube, LinkedIn (personal profiles), Facebook Pages,
Bluesky, Mastodon, Telegram, Discord, and X on paid plans. Not Threads, Reddit or Pinterest: never promise those.

## Post

1. Media: a public https link to the file is `video_url` or `photo_url`. A file on the user's device goes through
   `create_upload_link`, then `get_uploaded_file` until it returns `media_url`. TikTok and YouTube need a video (TikTok
   also takes photos); Instagram needs a photo or a video. LinkedIn and Bluesky get the text without the video.
2. Captions: `generate_posts` returns one draft per network and publishes nothing.
3. Show the exact text per network, the networks and the time. Wait for a yes. Nothing goes out without one.
4. TikTok only: the account owner must choose who sees the post (`privacy`: public, friends or private). Ask. With no
   answer PostWire posts it private, and say so.
5. Now: `post_to_social`. Later: `schedule_post` with `run_at` (ISO date with offset, or `"next_slot"`) and `timezone`,
   up to 365 days ahead.

```json
{
  "platforms": ["tiktok", "instagram"],
  "per_platform": {
    "tiktok": { "text": "3 seconds to fold a fitted sheet. Watch the corners." },
    "instagram": { "text": "The fitted sheet fold that finally worked for us." }
  },
  "video_url": "https://example.com/fitted-sheet.mp4",
  "privacy": "public",
  "run_at": "2027-01-15T19:00:00-05:00"
}
```

## After posting

- `get_post_status` returns each network's result and link. Videos keep processing for a minute or two.
- `list_scheduled_posts` shows the queue; `cancel_scheduled_post` removes one before it goes out.
- If a network refuses, the result says what happened and the fix. Tell the user; do not resend blindly.

## Free plan

1 business, 10 posts a month, 3 scheduled at a time, 5 AI drafts a day, 2 networks per post. Paid plans send to every connected network at
once: https://postwire.io/pricing/
