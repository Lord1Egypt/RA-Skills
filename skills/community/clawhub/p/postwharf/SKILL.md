---
name: postwharf
description: "Publish and schedule social media posts to Instagram, TikTok, X (Twitter), LinkedIn, YouTube, Facebook, Threads, Pinterest, Bluesky and Telegram from OpenClaw, Hermes, Claude Code or Codex. One post fitted to each network's rules, checked before it is queued, published now or scheduled in the brand's own time zone, with a delivery receipt from every network. Runs over the PostWharf MCP server (OAuth sign-in, no key to paste) or the wharf CLI. Use to post on social media, cross-post, schedule a week of posts, turn pictures into a carousel or a video into a Reel and a Short, check what was published, or find out why a network refused a post."
license: MIT
metadata:
  openclaw:
    emoji: "⚓"
    homepage: "https://postwharf.com/mcp"
  hermes:
    tags: ["social-media", "scheduler", "cross-posting", "instagram", "tiktok", "linkedin", "x", "twitter", "youtube", "facebook", "threads", "pinterest", "bluesky", "telegram"]
    category: social-media
---

# Publishing with PostWharf

PostWharf publishes one post to every channel the user has connected and reports, per network, what actually happened to it. Your job is to fit one idea to each network's rules, get a clear yes, then report each network separately.

## Setup (once)

If tools such as `list_channels` are not available, connect the PostWharf MCP server first. Sign-in is OAuth in the browser: the user signs in to PostWharf and picks the workspace (one workspace is one brand). Ask before running these commands, because the login step opens a page the user completes themselves.

- **OpenClaw:** `openclaw mcp set postwharf '{"url":"https://mcp.postwharf.com/mcp","transport":"streamable-http","auth":"oauth"}'`, then `openclaw mcp login postwharf`.
- **Hermes:** add to `~/.hermes/config.yaml`:
  ```yaml
  mcp_servers:
    postwharf:
      url: "https://mcp.postwharf.com/mcp"
      auth: oauth
  ```
  then `hermes mcp login postwharf`.
- **Claude Code:** `claude mcp add --transport http postwharf https://mcp.postwharf.com/mcp`
- **No MCP?** The CLI does the same work: `npm i -g postwharf`, then set `POSTWHARF_API_KEY` to the workspace key from Settings → API keys in the dashboard, and run `wharf --help`.

The user needs a PostWharf account. Every account starts on the free plan: 20 posts a month to every network they connect, no card (https://postwharf.com/pricing).

## Workflow

1. **Know the brand.** `get_workspace` gives the workspace name and its time zone. One connection reaches one workspace; never assume these channels are all the user has.
2. **Find the channels.** `list_channels`. Post targets are channel ids from here. Use only channels with `connected: true`. If a network the user named has no connected channel, `connect_channel` gives them a link to sign in to that network themselves. When they say they have finished, call `connect_channel` again with the same platform and the `state` it returned, then check `list_channels` shows the account with `connected: true` before posting to it.
3. **Read the rules.** `describe_networks` for the networks involved: the text ceiling, how many pictures and videos each takes, the shapes (`post_types`) each offers, and each network's own settings. If it disagrees with anything in this skill, trust `describe_networks`.
4. **Draft per network.** Fit the text to the tightest ceiling, or write a separate version for a channel in `overrides`. A 280-character X post and a 3,000-character LinkedIn post are different posts.
5. **Attach media.** A file already at a public https address goes through `upload_media` with its URL. A file on disk goes through `stage_upload` (exact content type and byte count), then the upload it returns. Show the user which local files you will upload first. Write alt text for every picture with `describe_media`. PostWharf never crops, resizes or re-encodes, so files must already be in a shape each network takes.
6. **Choose the shape.** A post is a feed post unless you say otherwise. Several pictures are a `carousel` where the network has one; a vertical video is a `reel` on Instagram and Facebook and a `short` on YouTube. When the channels are on different networks, set `post_type` per channel inside `overrides`, because a network with no shape of that name refuses the whole post.
7. **Check it.** `validate_post` answers channel by channel, publishes nothing and spends nothing. Fix every reason it gives and check again.
8. **Confirm.** Show the final text, the channels, the media and when it goes out. Publishing is public, so wait for a clear yes unless the user already gave all of it in so many words.
9. **Publish or schedule.** `create_post` publishes now; `schedule_post` takes `publish_at`. A bare wall-clock time such as `2027-01-12T09:00` is read in the workspace's own time zone and stays 09:00 through a daylight-saving change; add an offset only for an exact instant. For a calendar, `schedule_many` queues many posts in one call and reports each one.
10. **Report honestly.** `health` lists under `delivers` the networks that publish for real; anything outside it was recorded, not sent. Then `get_status` until every delivery settles. Report each network on its own, with its link. A post is published only when its delivery says so; never call a queued or failed delivery a success.

## After publishing

- **Something failed:** `explain_error` says why in plain words and what to do (reconnect, change the file, shorten, retry, wait). `retry_post` sends again only to the networks that did not take it, never twice to one that did.
- **Change or pull a scheduled post:** `update_post` before it goes out; `cancel_post` to pull it or throw a draft away.
- **Drafts:** `save_draft` keeps a post without sending it; `list_drafts`, then `publish_draft` when the user approves.
- **What is coming:** `list_queue`. **What happened:** `list_events`. **How posts did:** `get_analytics` (Bluesky and Telegram report no figures).

## What this skill cannot do

Change a plan or take a payment, read or reply to comments and messages, edit media, or remove a connected channel (that is done in the dashboard). Say so plainly rather than calling a tool that looks close.
