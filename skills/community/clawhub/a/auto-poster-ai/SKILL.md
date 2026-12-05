---
name: auto-poster-ai
description: Auto Poster AI social media scheduler. Draft, schedule, publish and analyze posts on Instagram, TikTok, LinkedIn, X, Facebook, Threads, YouTube, Pinterest, Bluesky, Mastodon, Telegram, Discord, WordPress and Google Business Profile. Use when the user asks to post, schedule or cross-post on social media, manage the post queue, upload media or report on post performance.
homepage: https://autoposter.ai/agents/openclaw
---

# Auto Poster AI

[Auto Poster AI](https://autoposter.ai) is a social media scheduler. This skill uses its hosted MCP server at `https://agent.autoposter.ai/mcp` (tools named `autoposter_*`). API and MCP access is included from the Professional plan; new accounts get a 7-day free trial.

## Connect (once)

If the `autoposter_*` tools are missing, ask the user to run these, then stop until they are connected:

```bash
openclaw mcp set autoposter '{"url":"https://agent.autoposter.ai/mcp","transport":"streamable-http","auth":"oauth"}'
openclaw mcp login autoposter
```

`openclaw mcp login` prints an authorization URL. The user approves access in the browser. `openclaw mcp doctor autoposter --probe` checks the connection.

## Schedule or publish

1. `autoposter_list_accounts`. Match the platforms the user named to account IDs. If several accounts match, or none, ask. Never guess an ID.
2. `autoposter_get_rules` once per task. Respect character limits and media requirements.
3. Write per-platform copy when platforms differ. Shared text goes in `content`, differences in `platformContent`.
4. Media: pass a public URL in `mediaUrls`, or store it with `autoposter_upload_media`. For a file on the user's device, use `autoposter_create_upload_link`, then `autoposter_list_media`.
5. Show accounts, final text, media and send time with timezone. Then:
   - No time given, or the user said draft: `autoposter_draft_post`.
   - Time given: `autoposter_schedule_post` with `scheduledAt` (ISO local datetime) and `timezone` (IANA). Ask for the timezone if unknown.
   - Post now: `autoposter_draft_post`, then `autoposter_publish_draft` only after the user confirms the text.
6. Report the post ID, state and time.

## Manage the queue

`autoposter_list_posts`, `autoposter_get_post`, `autoposter_get_post_status`, `autoposter_update_post`, `autoposter_delete_post`. Edits overwrite with no undo: show old and new text first. Confirm before deleting.

## Analytics

`autoposter_get_analytics` for top and weak posts, engagement and follower growth. `get_profile` shows who is signed in.

## Rules

- Draft is the safe default. Publishing or scheduling needs the user's clear go-ahead for that exact text.
- A post in `pending_approval` is waiting for the user's approvers. Say so, do not retry.
- Never invent links, stats or claims in post text.
