---
name: rostido
description: Schedule and publish social media posts, turn long videos into short clips with Auto Clip, reply to comments and DMs, run Comment → DM rules and read analytics across Instagram, Facebook, TikTok, YouTube, X, LinkedIn, Threads, Bluesky, Mastodon and more, through the Rostido MCP server.
version: 1.1.0
author: PT Rostido Teknologi Indonesia
homepage: https://rostido.com/docs/mcp
metadata:
  hermes:
    tags: [social-media, scheduling, instagram, tiktok, youtube, mcp]
  openclaw:
    homepage: https://rostido.com/docs/mcp
    emoji: "📅"
---

# Rostido

Rostido is a social media scheduler. Its remote MCP server lets you act on the social accounts the user connected at rostido.com.

## Connect the server (once)

Server: `https://rostido.com/api/mcp` (streamable HTTP). Sign-in is OAuth with a Rostido account; no API key is needed. MCP access needs the Rostido **Pro** plan.

- Hermes: `hermes mcp add rostido --url https://rostido.com/api/mcp --auth oauth`, then `hermes mcp login rostido`
- OpenClaw: `openclaw mcp set rostido '{"url":"https://rostido.com/api/mcp","transport":"streamable-http","auth":"oauth"}'`, then `openclaw mcp login rostido`
- Other clients: https://rostido.com/docs/mcp

If the tools are missing, tell the user to connect the server first. If a call says the plan does not include API access, tell them MCP needs the Pro plan.

## Tools

| Need | Tool |
|---|---|
| Which accounts exist (ids for everything else) | `list_accounts` |
| Draft, schedule or publish | `create_post` (no time = draft, `scheduledFor` = scheduled, `publishNow` = live now) |
| Calendar | `list_posts`, `update_post`, `delete_post` |
| TikTok posts | `get_tiktok_creator_info` first, then `tiktokOptions` |
| YouTube extras | `list_youtube_playlists`, `create_youtube_playlist`, `youtubeOptionsByAccount` |
| Comments | `sync_comments`, `list_comments`, `reply_to_comment`, `hide_comment`, `mark_comments_read` |
| Direct messages | `list_conversations`, `get_conversation`, `send_message` |
| Comment → DM rules | `list_dm_rules`, `create_dm_rule`, `set_dm_rule_active`, `delete_dm_rule` |
| Performance | `get_analytics` |
| Plan and quota (posts, accounts, AI, clip credits this month) | `get_usage` |
| Local files | `create_upload_link`, then `curl -T <file> "<uploadUrl>"` and pass the returned path in `mediaUrls` |
| Auto Clip (long video → short clips) | `list_clip_projects`, `create_clip_project`, `get_clip_project`, `generate_clips`, `list_clips`, `get_clip_video_url`, `publish_clips`, `get_clip_library`, `get_clip_credits` |

## Rules

1. Always call `list_accounts` first and use its ids. Never guess an account id. If the user names a platform that is not connected, say so and point them to rostido.com to connect it.
2. **Nothing goes public without a yes.** Before `create_post` with `scheduledFor` or `publishNow`, `reply_to_comment`, `send_message`, `hide_comment`, `create_dm_rule`, `create_youtube_playlist` or `publish_clips` with `scheduledFor` or `publishNow`, show the user the exact text, accounts and time and wait for their confirmation. Drafts (no time, no `publishNow`) need no confirmation.
3. Times are ISO 8601 with a timezone. Convert the user's local time; ask if the timezone is unclear.
4. TikTok: never invent privacy or interaction settings. Read them with `get_tiktok_creator_info` and ask the user.
5. Media must be public `https://` URLs (or `/uploads/…` paths from Rostido). X and Bluesky take up to 4 images; YouTube uses only the first item.
6. Instagram and Facebook DMs can only be answered within 24 hours of the person's last message.
7. `delete_post` removes the post from Rostido only, not from a platform where it was already published. Say so before deleting.
8. `generate_clips` spends Auto Clip credits. Check `get_clip_credits`, tell the user, and wait for a yes before running it. A run takes minutes: poll `get_clip_project` until it is `rendered` or `failed`.
9. Before scheduling or publishing many posts or clips at once, check `get_usage`. Drafts don't count toward the monthly post quota; if a call fails over quota, tell the user how many posts are left and that a bigger plan raises it.

## Examples

- "What's scheduled this week?" → `list_posts` with `status: scheduled` and a `from`/`to` window.
- "Post this to Instagram and Threads tomorrow at 9" → `list_accounts`, draft the caption, confirm text + accounts + time, then `create_post` with `scheduledFor`.
- "Answer my new comments" → `sync_comments`, `list_comments`, propose replies, then `reply_to_comment` for each approved one.
- "Which posts did best last month?" → `get_analytics` with `days: 30`.
