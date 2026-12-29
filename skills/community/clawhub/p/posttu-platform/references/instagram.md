# Instagram Platform API Reference

Manage Instagram accounts: profile, posts, comments, messaging and analytics.

These tools act on a **connected Instagram channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected Instagram channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`instagram:read` for reads, `instagram:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (19)

## Account

### `instagram_account_me`

Get the authenticated Instagram creator profile

- Scope: `instagram:read`
- REST: `GET /api/v1/instagram/account/me`
- Params: `channelId` (Required)

## Messaging

### `instagram_conversations`

List Instagram DM conversations

- Scope: `instagram:read`
- REST: `POST /api/v1/instagram/conversations`
- Params: `channelId` (Required), `fields` (Optional), `limit` (Optional)
### `instagram_conversations_messages`

List Instagram conversation messages

- Scope: `instagram:read`
- REST: `GET /api/v1/instagram/conversations/messages`
- Params: `channelId` (Required), `chatId` (Required)
### `instagram_conversations_message_send`

Send an Instagram DM

- Scope: `instagram:write`
- REST: `POST /api/v1/instagram/conversations/message/send`
- Params: `channelId` (Required), `chatId` (Required), `messageData` (Required), `idempotencyKey` (Optional)

## Analytics

### `instagram_analytics`

Query Instagram account analytics

- Scope: `instagram:read`
- REST: `POST /api/v1/instagram/analytics`
- Params: `channelId` (Required), `metric` (Required), `period` (Optional), `timeframe` (Optional), `breakdown` (Optional), `metricType` (Optional), `since` (Optional), `until` (Optional)
### `instagram_analytics_content`

Get Instagram content performance metrics

- Scope: `instagram:read`
- REST: `GET /api/v1/instagram/analytics/content`
- Params: `channelId` (Required)
### `instagram_analytics_follower_growth`

Get Instagram follower growth metrics

- Scope: `instagram:read`
- REST: `GET /api/v1/instagram/analytics/follower-growth`
- Params: `channelId` (Required)
### `instagram_analytics_profile_activity`

Get Instagram profile activity metrics

- Scope: `instagram:read`
- REST: `GET /api/v1/instagram/analytics/profile-activity`
- Params: `channelId` (Required)
### `instagram_posts_analytics`

Get Instagram post analytics

- Scope: `instagram:read`
- REST: `GET /api/v1/instagram/posts/analytics`
- Params: `channelId` (Required), `postId` (Required), `type` (Required)
### `instagram_posts_metrics`

Get Instagram post metrics

- Scope: `instagram:read`
- REST: `POST /api/v1/instagram/posts/metrics`
- Params: `clientDetails` (Required), `type` (Required), `postId` (Required)

## Posts

### `instagram_posts_get`

Get an Instagram post

- Scope: `instagram:read`
- REST: `GET /api/v1/instagram/posts/item`
- Params: `channelId` (Required), `postId` (Required)
### `instagram_posts_list`

List Instagram posts

- Scope: `instagram:read`
- REST: `GET /api/v1/instagram/posts`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)
### `instagram_posts_publishing_limit`

Get the Instagram publishing limit

- Scope: `instagram:read`
- REST: `GET /api/v1/instagram/posts/publishing-limit`
- Params: `channelId` (Required)

## Comments

### `instagram_posts_comments_create`

Create an Instagram comment

- Scope: `instagram:write`
- REST: `POST /api/v1/instagram/posts/comments/create`
- Params: `channelId` (Required), `externalCommentId` (Optional), `externalPostId` (Optional), `messageData` (Required), `isReply` (Optional), `idempotencyKey` (Optional)
### `instagram_posts_comments_delete`

Delete an Instagram comment

- Scope: `instagram:write`
- REST: `POST /api/v1/instagram/posts/comments/delete`
- Params: `channelId` (Required), `externalCommentId` (Required), `idempotencyKey` (Optional)
### `instagram_posts_comments_hide`

Hide an Instagram comment

- Scope: `instagram:write`
- REST: `POST /api/v1/instagram/posts/comments/hide`
- Params: `channelId` (Required), `externalCommentId` (Required), `hide` (Optional), `idempotencyKey` (Optional)
### `instagram_posts_comments_get`

Get an Instagram comment

- Scope: `instagram:read`
- REST: `POST /api/v1/instagram/posts/comments/get`
- Params: `channelId` (Required), `commentId` (Required), `fields` (Optional)
### `instagram_posts_comments_replies`

List Instagram comment replies

- Scope: `instagram:read`
- REST: `POST /api/v1/instagram/posts/comments/replies`
- Params: `channelId` (Required), `commentId` (Required), `fields` (Optional)

## Media

### `instagram_posts_media`

Get raw Instagram media fields

- Scope: `instagram:read`
- REST: `POST /api/v1/instagram/posts/media`
- Params: `channelId` (Required), `postId` (Required), `fields` (Optional), `edges` (Optional)
