---
name: unsora-social-scheduler
description: Schedule and publish social posts to the user's connected Instagram, TikTok, YouTube, Facebook, X, LinkedIn and other accounts with Unsora, and generate the media for them (AI images, video, talking avatars, music, voiceovers, and short clips cut from long videos). Use when the user wants to plan, schedule, post or retry social content, see how a post performed, or make an image, video, clip or audio to post.
version: 1.0.2
metadata:
  openclaw:
    emoji: "📅"
    homepage: https://tryunsora.com
---
# Unsora: schedule social posts, and make what goes in them

Unsora posts and schedules to the social accounts the user connected at
https://tryunsora.com, and generates images, video, avatars, music, voiceovers
and clips to post. Generation spends the user's Unsora credits.

## First: check Unsora is connected

1. **You can see Unsora's MCP tools** (`get_accounts`, `create_post`,
   `create_image`, ...): use them. A tool that answers "not authenticated" means
   the user signs in again through this app's MCP settings.
2. **You can't**: Unsora isn't set up here. Don't install anything yourself.
   Tell the user to add `https://mcp.tryunsora.com/mcp` as an MCP server in this
   app and sign in to Unsora in the browser when it asks. Never ask the user to
   paste an API key into the chat.

## Schedule or publish a post

1. `get_subscription`: posting needs a paid plan (`isActive` is true). If it's
   false, tell the user and stop.
2. `get_accounts`: find the accounts to post to. Accounts are connected at
   tryunsora.com, not through these tools.
3. Media must be a URL Unsora can fetch. For a file the user has, use
   `upload_file` (a public URL, or base64 for a small file); for a large file on
   their device, `list_uploads` gives them an upload button. Generated media
   is already usable: pass its `outputUrl`.
4. Create the post:
   - `compose_post`, where the app can show Unsora's composer: it opens prefilled
     and the user finishes there.
   - `create_post` otherwise. Pass `scheduled_at` (ISO time, at least 2 minutes
     ahead) to schedule, or `publishNow: true` to post now. With neither it's
     saved as a draft.
   Confirm the caption, accounts and time with the user before posting now.
5. Follow up:
   - `list_posts` / `get_post` show status. `update_post` changes a scheduled
     post; `publish_post` publishes a draft.
   - A post that is `FAILED` or `PARTIALLY_PUBLISHED`: call `retry_post`. It
     retries only the accounts that failed; a new post would publish twice to
     the ones that worked.
   - `get_post_analytics`: views, likes, comments and shares.

## Make the media

Confirm the request before any generation, since each one spends credits.
`get_price` quotes the cost and `get_credits` shows the balance.

| Job | Start with | Then |
|---|---|---|
| Image | `create_image` (`list_models` for options) | `wait_for_image` |
| Image, then schedule it | `create_image_and_schedule` | |
| Video | `create_video` | `wait_for_video` |
| Talking-avatar video | `create_avatar_video` | `wait_for_video` |
| Music | `create_music` | `wait_for_music` |
| Voiceover | `create_voiceover` (`list_voiceover_voices`) | `wait_for_voiceover` |
| Clips from a long video | `create_clipping` (YouTube link or direct video URL) | `wait_for_clipping` |
| Upscale | `upscale_image`, `upscale_video` | the matching `wait_for_*` |

Each create tool returns a generation id. Where the app shows Unsora's preview
panel it tracks progress itself; otherwise call the matching `wait_for_*` until
the status is `COMPLETED` or `FAILED`. The file is at `outputUrl`, ready to
pass to `create_post`. Earlier results are in `list_generations`.

Only clip or post media the user owns or has permission to use.
