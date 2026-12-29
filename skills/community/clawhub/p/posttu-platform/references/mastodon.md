# Mastodon Platform API Reference

Manage Mastodon accounts: profile, statuses, polls, comments, conversations and media.

These tools act on a **connected Mastodon channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected Mastodon channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`mastodon:read` for reads, `mastodon:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (38)

## Account

### `mastodon_account_me`

Get the authenticated Mastodon account

- Scope: `mastodon:read`
- REST: `GET /api/v1/mastodon/account/me`
- Params: `channelId` (Required), `instanceUrl` (Optional)
### `mastodon_account_update`

Update the Mastodon profile

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/account/update`
- Params: `channelId` (Required), `instanceUrl` (Optional), `display_name` (Optional), `note` (Optional), `locked` (Optional), `bot` (Optional), `fields_attributes` (Optional), `idempotencyKey` (Optional)

## Users

### `mastodon_users_get`

Get a Mastodon account

- Scope: `mastodon:read`
- REST: `GET /api/v1/mastodon/users/item`
- Params: `channelId` (Required), `instanceUrl` (Optional), `userId` (Required)
### `mastodon_users_statuses`

List Mastodon account statuses

- Scope: `mastodon:read`
- REST: `POST /api/v1/mastodon/users/statuses`
- Params: `channelId` (Required), `instanceUrl` (Optional), `accountId` (Required), `limit` (Optional), `max_id` (Optional), `since_id` (Optional), `min_id` (Optional), `only_media` (Optional), `exclude_replies` (Optional), `exclude_reblogs` (Optional), `pinned` (Optional), `tagged` (Optional)
### `mastodon_users_relationships`

Get Mastodon account relationships

- Scope: `mastodon:read`
- REST: `POST /api/v1/mastodon/users/relationships`
- Params: `channelId` (Required), `instanceUrl` (Optional), `accountIds` (Required)
### `mastodon_users_follow`

Follow a Mastodon account

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/users/follow`
- Params: `channelId` (Required), `instanceUrl` (Optional), `targetAccountId` (Required), `idempotencyKey` (Optional)
### `mastodon_users_unfollow`

Unfollow a Mastodon account

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/users/unfollow`
- Params: `channelId` (Required), `instanceUrl` (Optional), `userId` (Required), `idempotencyKey` (Optional)
### `mastodon_users_block`

Block a Mastodon account

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/users/block`
- Params: `channelId` (Required), `instanceUrl` (Optional), `userId` (Required), `idempotencyKey` (Optional)
### `mastodon_users_unblock`

Unblock a Mastodon account

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/users/unblock`
- Params: `channelId` (Required), `instanceUrl` (Optional), `userId` (Required), `idempotencyKey` (Optional)
### `mastodon_users_mute`

Mute a Mastodon account

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/users/mute`
- Params: `channelId` (Required), `instanceUrl` (Optional), `userId` (Required), `idempotencyKey` (Optional)
### `mastodon_users_unmute`

Unmute a Mastodon account

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/users/unmute`
- Params: `channelId` (Required), `instanceUrl` (Optional), `userId` (Required), `idempotencyKey` (Optional)

## Search

### `mastodon_search`

Search Mastodon accounts, statuses and hashtags

- Scope: `mastodon:read`
- REST: `POST /api/v1/mastodon/search`
- Params: `channelId` (Required), `instanceUrl` (Optional), `q` (Required), `type` (Optional), `resolve` (Optional), `limit` (Optional), `max_id` (Optional), `min_id` (Optional)

## Posts

### `mastodon_posts_get`

Get Mastodon statuses

- Scope: `mastodon:read`
- REST: `GET /api/v1/mastodon/posts/item`
- Params: `channelId` (Required), `instanceUrl` (Optional), `postIds` (Required)
### `mastodon_posts_list`

List Mastodon statuses

- Scope: `mastodon:read`
- REST: `GET /api/v1/mastodon/posts`
- Params: `channelId` (Required), `instanceUrl` (Optional), `limit` (Optional), `cursor` (Optional)
### `mastodon_posts_delete`

Delete Mastodon statuses

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/posts/delete`
- Params: `channelId` (Required), `instanceUrl` (Optional), `postIds` (Required), `idempotencyKey` (Optional)
### `mastodon_posts_update`

Update a Mastodon status

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/posts/update`
- Params: `channelId` (Required), `instanceUrl` (Optional), `externalPostId` (Required), `status` (Optional), `media_ids` (Optional), `sensitive` (Optional), `spoiler_text` (Optional), `language` (Optional), `poll` (Optional), `idempotencyKey` (Optional)
### `mastodon_posts_like`

Favourite a Mastodon status

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/posts/like`
- Params: `channelId` (Required), `instanceUrl` (Optional), `externalPostId` (Required), `idempotencyKey` (Optional)
### `mastodon_posts_unlike`

Unfavourite a Mastodon status

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/posts/unlike`
- Params: `channelId` (Required), `instanceUrl` (Optional), `externalPostId` (Required), `idempotencyKey` (Optional)
### `mastodon_posts_reblog`

Boost a Mastodon status

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/posts/reblog`
- Params: `channelId` (Required), `instanceUrl` (Optional), `externalPostId` (Required), `idempotencyKey` (Optional)
### `mastodon_posts_unreblog`

Unboost a Mastodon status

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/posts/unreblog`
- Params: `channelId` (Required), `instanceUrl` (Optional), `externalPostId` (Required), `idempotencyKey` (Optional)
### `mastodon_posts_pin`

Pin a Mastodon status

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/posts/pin`
- Params: `channelId` (Required), `instanceUrl` (Optional), `externalPostId` (Required), `idempotencyKey` (Optional)
### `mastodon_posts_unpin`

Unpin a Mastodon status

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/posts/unpin`
- Params: `channelId` (Required), `instanceUrl` (Optional), `externalPostId` (Required), `idempotencyKey` (Optional)
### `mastodon_posts_bookmark`

Bookmark a Mastodon status

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/posts/bookmark`
- Params: `channelId` (Required), `instanceUrl` (Optional), `externalPostId` (Required), `idempotencyKey` (Optional)
### `mastodon_posts_unbookmark`

Unbookmark a Mastodon status

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/posts/unbookmark`
- Params: `channelId` (Required), `instanceUrl` (Optional), `externalPostId` (Required), `idempotencyKey` (Optional)
### `mastodon_posts_mute`

Mute a Mastodon status

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/posts/mute`
- Params: `channelId` (Required), `instanceUrl` (Optional), `externalPostId` (Required), `idempotencyKey` (Optional)
### `mastodon_posts_unmute`

Unmute a Mastodon status

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/posts/unmute`
- Params: `channelId` (Required), `instanceUrl` (Optional), `externalPostId` (Required), `idempotencyKey` (Optional)

## Polls

### `mastodon_polls_get`

Get a Mastodon poll

- Scope: `mastodon:read`
- REST: `GET /api/v1/mastodon/polls/item`
- Params: `channelId` (Required), `instanceUrl` (Optional), `pollId` (Required)
### `mastodon_polls_vote`

Vote in a Mastodon poll

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/polls/vote`
- Params: `channelId` (Required), `instanceUrl` (Optional), `pollId` (Required), `choices` (Required), `idempotencyKey` (Optional)

## Comments

### `mastodon_posts_comments_get`

Get a Mastodon comment thread

- Scope: `mastodon:read`
- REST: `GET /api/v1/mastodon/posts/comments/item`
- Params: `channelId` (Required), `instanceUrl` (Optional), `externalPostId` (Required)
### `mastodon_posts_comments_create`

Reply to a Mastodon status

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/posts/comments/create`
- Params: `channelId` (Required), `instanceUrl` (Optional), `externalCommentId` (Optional), `externalPostId` (Optional), `messageData` (Required), `idempotencyKey` (Optional)
### `mastodon_posts_comments_delete`

Delete a Mastodon comment

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/posts/comments/delete`
- Params: `channelId` (Required), `instanceUrl` (Optional), `externalCommentId` (Required), `idempotencyKey` (Optional)

## Conversations

### `mastodon_conversations`

List Mastodon conversations

- Scope: `mastodon:read`
- REST: `GET /api/v1/mastodon/conversations`
- Params: `channelId` (Required), `instanceUrl` (Optional), `limit` (Optional), `max_id` (Optional), `since_id` (Optional), `min_id` (Optional)
### `mastodon_conversations_read`

Mark a Mastodon conversation as read

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/conversations/read`
- Params: `channelId` (Required), `instanceUrl` (Optional), `conversationId` (Required), `idempotencyKey` (Optional)
### `mastodon_conversations_delete`

Delete a Mastodon conversation

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/conversations/delete`
- Params: `channelId` (Required), `instanceUrl` (Optional), `conversationId` (Required), `idempotencyKey` (Optional)
### `mastodon_conversations_find_by_status`

Find the conversation related to a status

- Scope: `mastodon:read`
- REST: `POST /api/v1/mastodon/conversations/find-by-status`
- Params: `channelId` (Required), `instanceUrl` (Optional), `statusId` (Required), `senderAccountId` (Required), `inReplyToId` (Optional)
### `mastodon_conversations_message_send`

Send a Mastodon direct message

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/conversations/message/send`
- Params: `channelId` (Required), `instanceUrl` (Optional), `chatId` (Required), `messageData` (Required), `idempotencyKey` (Optional)

## Media

### `mastodon_media_get`

Get a Mastodon media attachment

- Scope: `mastodon:read`
- REST: `GET /api/v1/mastodon/media/item`
- Params: `channelId` (Required), `instanceUrl` (Optional), `mediaId` (Required)
### `mastodon_media_update`

Update a Mastodon media attachment

- Scope: `mastodon:write`
- REST: `POST /api/v1/mastodon/media/update`
- Params: `channelId` (Required), `instanceUrl` (Optional), `mediaId` (Required), `description` (Optional), `focus` (Optional), `idempotencyKey` (Optional)
