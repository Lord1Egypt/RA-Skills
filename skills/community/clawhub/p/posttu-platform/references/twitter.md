# Twitter Platform API Reference

Manage X (Twitter) accounts: profile, posts, replies and direct messages.

These tools act on a **connected Twitter channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected Twitter channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`twitter:read` for reads, `twitter:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (15)

## Account

### `twitter_account_me`

Get the authenticated X creator profile. Returns the X profile of the authenticated creator for the given channel.

- Scope: `twitter:read`
- REST: `GET /api/v1/twitter/account/me`
- Params: `channelId` (Required)
### `twitter_profile`

Look up an X user. Resolves an X user by ID, or by username when `isUsername` is true.

- Scope: `twitter:read`
- REST: `GET /api/v1/twitter/profile`
- Params: `channelId` (Required), `userId` (Required), `isUsername` (Optional)

## Messaging

### `twitter_conversations`

List X DM conversations. Lists the channel's direct-message conversations, paginated by X pagination token.

- Scope: `twitter:read`
- REST: `GET /api/v1/twitter/conversations`
- Params: `channelId` (Required), `paginationToken` (Optional)
### `twitter_conversations_messages`

List X conversation messages. Lists messages in a direct-message conversation, paginated.

- Scope: `twitter:read`
- REST: `GET /api/v1/twitter/conversations/messages`
- Params: `channelId` (Required), `chatId` (Required), `paginationToken` (Optional)
### `twitter_conversations_message_send`

Send an X direct message. Sends a direct message in a conversation, optionally with media.

- Scope: `twitter:write`
- REST: `POST /api/v1/twitter/conversations/message/send`
- Params: `channelId` (Required), `chatId` (Required), `messageData` (Required), `forceEncrypted` (Optional), `forceStandard` (Optional), `idempotencyKey` (Optional)
### `twitter_conversations_by_user`

List X conversations with a user. Lists DM conversations with a specific X user, paginated.

- Scope: `twitter:read`
- REST: `GET /api/v1/twitter/conversations/by-user`
- Params: `channelId` (Required), `userId` (Required), `paginationToken` (Optional)

## Posts

### `twitter_posts_get`

Get tweets. Retrieves one or more tweets by ID. If only some results are available, partial is true and warnings identify missing results by zero-based input index where known.

- Scope: `twitter:read`
- REST: `GET /api/v1/twitter/posts/item`
- Params: `channelId` (Required), `tweetId` (Required)
### `twitter_posts_list`

List X posts. Lists the channel's tweets, paginated.

- Scope: `twitter:read`
- REST: `GET /api/v1/twitter/posts`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)
### `twitter_posts_delete`

Delete X posts. Deletes one or more tweets by ID.

- Scope: `twitter:write`
- REST: `POST /api/v1/twitter/posts/delete`
- Params: `channelId` (Required), `tweetIds` (Required), `idempotencyKey` (Optional)
### `twitter_posts_like`

Like an X post. Likes a tweet.

- Scope: `twitter:write`
- REST: `POST /api/v1/twitter/posts/like`
- Params: `channelId` (Required), `tweetId` (Required), `idempotencyKey` (Optional)
### `twitter_posts_unlike`

Unlike an X post. Removes a like from a tweet.

- Scope: `twitter:write`
- REST: `POST /api/v1/twitter/posts/unlike`
- Params: `channelId` (Required), `tweetId` (Required), `idempotencyKey` (Optional)
### `twitter_posts_repost`

Repost an X post. Reposts a tweet.

- Scope: `twitter:write`
- REST: `POST /api/v1/twitter/posts/repost`
- Params: `channelId` (Required), `tweetId` (Required), `idempotencyKey` (Optional)
### `twitter_posts_unrepost`

Unrepost an X post. Removes a repost from a tweet.

- Scope: `twitter:write`
- REST: `POST /api/v1/twitter/posts/unrepost`
- Params: `channelId` (Required), `tweetId` (Required), `idempotencyKey` (Optional)

## Comments

### `twitter_posts_comments_create`

Reply to an X post. Creates a reply on a tweet, optionally with media from the workspace.

- Scope: `twitter:write`
- REST: `POST /api/v1/twitter/posts/comments/create`
- Params: `channelId` (Required), `externalCommentId` (Optional), `externalPostId` (Optional), `messageData` (Required), `idempotencyKey` (Optional)
### `twitter_posts_comments_delete`

Delete an X comment. Deletes a tweet reply by ID.

- Scope: `twitter:write`
- REST: `POST /api/v1/twitter/posts/comments/delete`
- Params: `channelId` (Required), `externalCommentId` (Required), `externalPostId` (Optional), `idempotencyKey` (Optional)
