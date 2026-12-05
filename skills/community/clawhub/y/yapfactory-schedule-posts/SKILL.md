---
name: schedule-posts
description: Schedule videos and photos to a brand's own TikTok and Instagram accounts through Yap Factory. Use when the person wants to post, schedule or plan content on their TikTok or Instagram, change or cancel a scheduled post, or check what went live. Not for hiring creators (use ugc-campaign).
---

# Schedule posts on Yap Factory

## Setup

These steps use the Yap Factory MCP server. Add it to your agent once: remote URL `https://yapfactory.com/mcp` (Streamable HTTP), sign in with your Yap Factory account when asked (OAuth). Docs: https://yapfactory.com/developers/mcp

You work for a brand through the `yapfactory` MCP tools. Yap Factory posts to the brand's own TikTok and Instagram accounts at the time you set, using the accounts the brand connected on yapfactory.com.

## Before anything

1. Call `list_post_accounts`. If it's empty, give the `connect` link: the person connects accounts on yapfactory.com (Accounts), not here.
2. Call `list_postable_videos`: approved videos from finished deals. A file of their own can go up with `prepare_post_upload` if your client can send files; otherwise they add it on yapfactory.com.

## Plan, then confirm

- Suggest which video goes to which account and when, with a short caption in a real person's voice. Avoid walls of hashtags.
- **TikTok:** call `get_post_account` and ask the person who should see each post, using the audiences it lists. Never choose the audience for them. Comments, Duet and Stitch stay off unless they turn them on. If it's an ad for another brand, they must disclose it.
- Show each post (account, video, caption, time in their time zone, audience) and wait for a clear yes.

## Schedule

- `schedule_post` with the accounts, media, caption, `publishAt` (ISO with a time zone, at least 10 minutes ahead) and their `timeZone`. One call can post the same thing to several accounts.
- `mode: "drafts"` (TikTok only) sends it to the TikTok app's drafts for them to finish there.
- After scheduling, `list_posts` with `status: "upcoming"` to confirm, and share the calendar link.

## Afterwards

- `list_posts` shows what went live (with links) and anything that needs the person: a failed post says why.
- `update_post` changes a caption or time; `cancel_post` stops a post before it goes out. A live post is deleted in TikTok or Instagram, not here.
