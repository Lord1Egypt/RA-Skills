# TikTok Platform API Reference

Manage TikTok Business accounts: profile, videos, comments, hashtags and mention analytics.

These tools act on a **connected TikTok channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected TikTok channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`tiktok:read` for reads, `tiktok:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (13)

## Account

### `tiktok_account_me`

Get the authenticated TikTok profile. Returns the TikTok Business profile of the authenticated creator for the given channel.

- Scope: `tiktok:read`
- REST: `POST /api/v1/tiktok/account/me`
- Params: `channelId` (Required)

## Posts

### `tiktok_posts_list`

List TikTok posts. Lists the channel's TikTok videos, or fetches specific ones by Posttu post IDs, paginated.

- Scope: `tiktok:read`
- REST: `POST /api/v1/tiktok/posts/list`
- Params: `channelId` (Required), `postIds` (Optional), `limit` (Optional), `cursor` (Optional)
### `tiktok_posts_list_all`

List all TikTok posts. Fetches all of the channel's TikTok videos, paginated internally up to maxVideos.

- Scope: `tiktok:read`
- REST: `POST /api/v1/tiktok/posts/list/all`
- Params: `channelId` (Required), `maxVideos` (Optional)
### `tiktok_posts_delete`

Delete TikTok posts. Deletes posts and marks them deleted in the workspace.

- Scope: `tiktok:write`
- REST: `POST /api/v1/tiktok/posts/delete`
- Params: `channelId` (Required), `postIds` (Required)

## Comments

### `tiktok_posts_comments_create`

Create a TikTok comment. Creates a comment on a TikTok video, or a reply when `externalCommentId` is provided.

- Scope: `tiktok:write`
- REST: `POST /api/v1/tiktok/posts/comments/create`
- Params: `channelId` (Required), `externalPostId` (Required), `messageData` (Required), `isReply` (Optional), `externalCommentId` (Optional)
### `tiktok_posts_comments_delete`

Delete a TikTok comment. Deletes a TikTok comment by ID.

- Scope: `tiktok:write`
- REST: `POST /api/v1/tiktok/posts/comments/delete`
- Params: `channelId` (Required), `externalCommentId` (Required)
### `tiktok_posts_comments_list`

List TikTok video comments. Lists a video's comments, paginated internally; extra parameters are forwarded to the TikTok API.

- Scope: `tiktok:read`
- REST: `POST /api/v1/tiktok/posts/comments/list`
- Params: `channelId` (Required), `videoId` (Required), `maxComments` (Optional)

## Hashtags

### `tiktok_hashtags_suggestions`

Get TikTok hashtag suggestions. Fetches hashtag suggestions for a keyword; extra parameters are forwarded to the TikTok API.

- Scope: `tiktok:read`
- REST: `POST /api/v1/tiktok/hashtags/suggestions`
- Params: `channelId` (Required), `keyword` (Required)

## Mentions

### `tiktok_mentions_posts`

List mentioned TikTok posts. Queries the channel's mentioned posts dataset; extra parameters are forwarded to the TikTok API.

- Scope: `tiktok:read`
- REST: `POST /api/v1/tiktok/mentions/posts`
- Params: `channelId` (Required)
### `tiktok_mentions_post`

Get a mentioned TikTok post. Fetches a single mentioned post; extra parameters are forwarded to the TikTok API.

- Scope: `tiktok:read`
- REST: `POST /api/v1/tiktok/mentions/post`
- Params: `channelId` (Required), `item_id` (Required)
### `tiktok_mentions_keywords`

List TikTok mention keywords. Queries the top mention-keyword dataset; extra parameters are forwarded to the TikTok API.

- Scope: `tiktok:read`
- REST: `POST /api/v1/tiktok/mentions/keywords`
- Params: `channelId` (Required)
### `tiktok_mentions_hashtags_posts`

List hashtag-mentioned TikTok posts. Queries the hashtag-mentioned posts dataset; extra parameters are forwarded to the TikTok API.

- Scope: `tiktok:read`
- REST: `POST /api/v1/tiktok/mentions/hashtags/posts`
- Params: `channelId` (Required)
### `tiktok_mentions_hashtags_valid`

Validate TikTok hashtags. Validates usable hashtags for a username; extra parameters are forwarded to the TikTok API.

- Scope: `tiktok:read`
- REST: `POST /api/v1/tiktok/mentions/hashtags/valid`
- Params: `channelId` (Required), `username` (Required)
