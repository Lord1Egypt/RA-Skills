# Bluesky Platform API Reference

Manage Bluesky accounts: profile, posts, comments, conversations and DMs.

These tools act on a **connected Bluesky channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected Bluesky channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`bluesky:read` for reads, `bluesky:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (23)

## Account

### `bluesky_account_me`

Get the authenticated Bluesky profile

- Scope: `bluesky:read`
- REST: `GET /api/v1/bluesky/account/me`
- Params: `channelId` (Required)

## Lists

### `bluesky_lists`

List Bluesky lists

- Scope: `bluesky:read`
- REST: `GET /api/v1/bluesky/lists`
- Params: `channelId` (Required)

## Users

### `bluesky_users_block`

Block a Bluesky user

- Scope: `bluesky:write`
- REST: `POST /api/v1/bluesky/users/block`
- Params: `channelId` (Required), `userId` (Required), `unblock` (Required), `idempotencyKey` (Optional)
### `bluesky_users_unblock`

Unblock a Bluesky user

- Scope: `bluesky:write`
- REST: `POST /api/v1/bluesky/users/unblock`
- Params: `channelId` (Required), `userId` (Required), `idempotencyKey` (Optional)
### `bluesky_users_mute`

Mute a Bluesky user

- Scope: `bluesky:write`
- REST: `POST /api/v1/bluesky/users/mute`
- Params: `channelId` (Required), `userId` (Required), `idempotencyKey` (Optional)
### `bluesky_users_unmute`

Unmute a Bluesky user

- Scope: `bluesky:write`
- REST: `POST /api/v1/bluesky/users/unmute`
- Params: `channelId` (Required), `userId` (Required), `idempotencyKey` (Optional)

## Mentions

### `bluesky_mentions`

List Bluesky mentions

- Scope: `bluesky:read`
- REST: `POST /api/v1/bluesky/mentions`
- Params: `channelId` (Required), `handle` (Required), `since` (Optional), `until` (Optional), `sort` (Optional), `limit` (Optional), `maxPages` (Optional)

## Feeds

### `bluesky_feeds`

Get the Bluesky home feed

- Scope: `bluesky:read`
- REST: `GET /api/v1/bluesky/feeds`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)

## Conversations

### `bluesky_conversations_message_send`

Send a Bluesky DM

- Scope: `bluesky:write`
- REST: `POST /api/v1/bluesky/conversations/message/send`
- Params: `channelId` (Required), `chatId` (Required), `messageData` (Required), `idempotencyKey` (Optional)
### `bluesky_conversations`

List Bluesky conversations

- Scope: `bluesky:read`
- REST: `GET /api/v1/bluesky/conversations`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)
### `bluesky_conversations_messages`

List Bluesky conversation messages

- Scope: `bluesky:read`
- REST: `GET /api/v1/bluesky/conversations/messages`
- Params: `channelId` (Required), `conversationId` (Required), `limit` (Optional), `cursor` (Optional)

## Posts

### `bluesky_posts_get`

Get Bluesky posts

- Scope: `bluesky:read`
- REST: `GET /api/v1/bluesky/posts/item`
- Params: `channelId` (Required), `postId` (Required)
### `bluesky_posts_list`

List Bluesky posts

- Scope: `bluesky:read`
- REST: `GET /api/v1/bluesky/posts`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)
### `bluesky_posts_delete`

Delete Bluesky posts

- Scope: `bluesky:write`
- REST: `POST /api/v1/bluesky/posts/delete`
- Params: `channelId` (Required), `postIds` (Required), `idempotencyKey` (Optional)
### `bluesky_posts_like`

Like a Bluesky post

- Scope: `bluesky:write`
- REST: `POST /api/v1/bluesky/posts/like`
- Params: `channelId` (Required), `externalPostId` (Required), `cid` (Optional), `idempotencyKey` (Optional)
### `bluesky_posts_repost`

Repost a Bluesky post

- Scope: `bluesky:write`
- REST: `POST /api/v1/bluesky/posts/repost`
- Params: `channelId` (Required), `externalPostId` (Required), `cid` (Optional), `idempotencyKey` (Optional)
### `bluesky_posts_global_find`

Resolve Bluesky posts by URL

- Scope: `bluesky:read`
- REST: `POST /api/v1/bluesky/posts/global/find`
- Params: `channelId` (Required), `postUrls` (Required)
### `bluesky_posts_global_like`

Like Bluesky posts by URL

- Scope: `bluesky:write`
- REST: `POST /api/v1/bluesky/posts/global/like`
- Params: `channelId` (Required), `postUrls` (Required), `idempotencyKey` (Optional)

## Comments

### `bluesky_posts_comments_create`

Reply to a Bluesky post

- Scope: `bluesky:write`
- REST: `POST /api/v1/bluesky/posts/comments/create`
- Params: `channelId` (Required), `externalCommentId` (Optional), `externalPostId` (Optional), `messageData` (Required), `idempotencyKey` (Optional)
### `bluesky_posts_comments_delete`

Delete a Bluesky comment

- Scope: `bluesky:write`
- REST: `POST /api/v1/bluesky/posts/comments/delete`
- Params: `channelId` (Required), `externalCommentId` (Required), `externalPostId` (Optional), `idempotencyKey` (Optional)
### `bluesky_posts_comments_hide`

Hide a Bluesky comment

- Scope: `bluesky:write`
- REST: `POST /api/v1/bluesky/posts/comments/hide`
- Params: `channelId` (Required), `externalCommentId` (Required), `externalPostId` (Required), `idempotencyKey` (Optional)
### `bluesky_posts_comments_report`

Report a Bluesky comment

- Scope: `bluesky:write`
- REST: `POST /api/v1/bluesky/posts/comments/report`
- Params: `channelId` (Required), `externalCommentId` (Required), `reason` (Required), `details` (Required), `idempotencyKey` (Optional)
### `bluesky_posts_comments_get`

Get a Bluesky comment thread

- Scope: `bluesky:read`
- REST: `POST /api/v1/bluesky/posts/comments/get`
- Params: `channelId` (Required), `externalPostId` (Required), `depth` (Optional), `directRepliesOnly` (Optional)
