# YouTube Platform API Reference

Manage YouTube channels: profile, videos, comments and media uploads.

These tools act on a **connected YouTube channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected YouTube channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`youtube:read` for reads, `youtube:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (8)

## Account

### `youtube_account_me`

Get the authenticated YouTube channel profile. Returns the YouTube channel profile for the given connected channel.

- Scope: `youtube:read`
- REST: `GET /api/v1/youtube/account/me`
- Params: `channelId` (Required)

## Posts

### `youtube_posts_get`

Get a YouTube video. Retrieves a single YouTube video by ID.

- Scope: `youtube:read`
- REST: `GET /api/v1/youtube/posts/item`
- Params: `channelId` (Required), `externalPostId` (Required)
### `youtube_posts_list`

List YouTube videos. Lists the channel's videos with normalized titles, thumbnails and URLs. The default page size is 10. POST accepts larger limits but returns at most 50 videos per page. Pass nextCursor as cursor to continue.

- Scope: `youtube:read`
- REST: `GET /api/v1/youtube/posts`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)
### `youtube_posts_delete`

Delete YouTube videos. Deletes one or more YouTube videos and marks them deleted in the workspace.

- Scope: `youtube:write`
- REST: `POST /api/v1/youtube/posts/delete`
- Params: `channelId` (Required), `postIds` (Required), `idempotencyKey` (Optional)

## Comments

### `youtube_posts_comments_create`

Create a YouTube comment. Creates a comment on a YouTube video, or a reply when `isReply` is true and `externalCommentId` is a comment ID.

- Scope: `youtube:write`
- REST: `POST /api/v1/youtube/posts/comments/create`
- Params: `channelId` (Required), `externalCommentId` (Optional), `externalPostId` (Optional), `messageData` (Required), `isReply` (Optional), `idempotencyKey` (Optional)
### `youtube_posts_comments_delete`

Delete a YouTube comment. Deletes a comment thread by ID.

- Scope: `youtube:write`
- REST: `POST /api/v1/youtube/posts/comments/delete`
- Params: `channelId` (Required), `externalCommentId` (Required), `idempotencyKey` (Optional)
### `youtube_posts_comments_get`

List YouTube comment threads. Supply exactly one of videoId, allThreadsRelatedToChannelId or id. When looking up thread IDs, omit searchTerms, maxResults and pageToken.

- Scope: `youtube:read`
- REST: `POST /api/v1/youtube/posts/comments/get`
- Params: `channelId` (Required), `videoId` (Optional), `allThreadsRelatedToChannelId` (Optional), `id` (Optional), `maxResults` (Optional), `order` (Optional), `searchTerms` (Optional), `pageToken` (Optional), `textFormat` (Optional)

## Media

### `youtube_media_upload`

Upload YouTube media. Uploads media (thumbnail or video file) from the media library to a YouTube video.

- Scope: `youtube:write`
- REST: `POST /api/v1/youtube/media/upload`
- Params: `channelId` (Required), `mediaId` (Required), `videoId` (Required), `mediaName` (Optional), `mediaType` (Required), `idempotencyKey` (Optional)
