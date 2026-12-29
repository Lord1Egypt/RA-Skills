# Facebook Platform API Reference

Manage Facebook pages: profile, posts, comments, messaging, uploads and insights.

These tools act on a **connected Facebook channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected Facebook channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`facebook:read` for reads, `facebook:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (22)

## Account

### `facebook_account_me`

Get the Facebook page profile

- Scope: `facebook:read`
- REST: `POST /api/v1/facebook/account/me`
- Params: `channelId` (Required), `userId` (Optional), `fields` (Optional)
### `facebook_account_picture`

Get the Facebook page picture

- Scope: `facebook:read`
- REST: `POST /api/v1/facebook/account/picture`
- Params: `channelId` (Required), `pageId` (Optional), `fields` (Optional)

## Analytics

### `facebook_account_overview`

Get Facebook page overview metrics

- Scope: `facebook:read`
- REST: `POST /api/v1/facebook/account/overview`
- Params: `channelId` (Required), `pageId` (Optional), `fields` (Optional)
### `facebook_analytics`

Query Facebook insights

- Scope: `facebook:read`
- REST: `POST /api/v1/facebook/analytics`
- Params: `channelId` (Required), `id` (Required), `metrics` (Optional), `since` (Optional), `until` (Optional), `period` (Optional), `breakdown` (Optional), `datePreset` (Optional), `showDescriptionFromApiDoc` (Optional)
### `facebook_posts_analytics_video`

Get Facebook video analytics

- Scope: `facebook:read`
- REST: `POST /api/v1/facebook/posts/analytics/video`
- Params: `channelId` (Required), `videoId` (Required), `metrics` (Required), `since` (Optional), `until` (Optional), `period` (Optional)

## Messaging

### `facebook_conversations`

List Facebook conversations

- Scope: `facebook:read`
- REST: `POST /api/v1/facebook/conversations`
- Params: `channelId` (Required), `fields` (Optional), `limit` (Optional)
### `facebook_conversations_messages`

List Facebook conversation messages

- Scope: `facebook:read`
- REST: `GET /api/v1/facebook/conversations/messages`
- Params: `channelId` (Required), `chatId` (Required)
### `facebook_conversations_message_send`

Send a Facebook DM

- Scope: `facebook:write`
- REST: `POST /api/v1/facebook/conversations/message/send`
- Params: `channelId` (Required), `chatId` (Required), `messageData` (Required), `idempotencyKey` (Optional)
### `facebook_conversations_get`

Get a Facebook conversation

- Scope: `facebook:read`
- REST: `POST /api/v1/facebook/conversations/get`
- Params: `channelId` (Required), `conversationId` (Required), `fields` (Optional)
### `facebook_conversations_list`

List conversations for a Facebook page

- Scope: `facebook:read`
- REST: `POST /api/v1/facebook/conversations/list`
- Params: `channelId` (Required), `pageId` (Optional), `fields` (Optional)
### `facebook_conversations_find`

Find the conversation with a Facebook user

- Scope: `facebook:read`
- REST: `GET /api/v1/facebook/conversations/find`
- Params: `channelId` (Required), `userId` (Required)
### `facebook_conversations_owned`

List conversations owned by the page

- Scope: `facebook:read`
- REST: `GET /api/v1/facebook/conversations/owned`
- Params: `channelId` (Required), `ownedOnly` (Optional)
### `facebook_conversations_message_get`

Get a Facebook message

- Scope: `facebook:read`
- REST: `POST /api/v1/facebook/conversations/message/get`
- Params: `channelId` (Required), `messageId` (Required), `fields` (Optional)
### `facebook_conversations_message_send_media`

Send a Facebook media attachment

- Scope: `facebook:write`
- REST: `POST /api/v1/facebook/conversations/message/send/media`
- Params: `channelId` (Required), `chatId` (Required), `type` (Required), `url` (Required), `isReusable` (Optional), `messagingType` (Optional), `idempotencyKey` (Optional)
### `facebook_conversations_message_send_images`

Send Facebook images in a conversation

- Scope: `facebook:write`
- REST: `POST /api/v1/facebook/conversations/message/send/images`
- Params: `channelId` (Required), `chatId` (Required), `imageUrls` (Required), `messagingType` (Optional), `idempotencyKey` (Optional)

## Posts

### `facebook_posts_get`

Get a Facebook post

- Scope: `facebook:read`
- REST: `GET /api/v1/facebook/posts/item`
- Params: `channelId` (Required), `postId` (Required)
### `facebook_posts_list`

List Facebook posts

- Scope: `facebook:read`
- REST: `GET /api/v1/facebook/posts`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)
### `facebook_posts_delete`

Delete Facebook posts

- Scope: `facebook:write`
- REST: `POST /api/v1/facebook/posts/delete`
- Params: `channelId` (Required), `postIds` (Required), `idempotencyKey` (Optional)
### `facebook_posts_overview`

Get Facebook post overview metrics

- Scope: `facebook:read`
- REST: `POST /api/v1/facebook/posts/overview`
- Params: `channelId` (Required), `postId` (Required), `includeComments` (Optional), `since` (Optional), `until` (Optional), `period` (Optional)

## Comments

### `facebook_posts_comments_create`

Create a Facebook comment

- Scope: `facebook:write`
- REST: `POST /api/v1/facebook/posts/comments/create`
- Params: `channelId` (Required), `externalCommentId` (Optional), `externalPostId` (Optional), `messageData` (Required), `idempotencyKey` (Optional)
### `facebook_posts_comments_delete`

Delete a Facebook comment

- Scope: `facebook:write`
- REST: `POST /api/v1/facebook/posts/comments/delete`
- Params: `channelId` (Required), `externalCommentId` (Required), `idempotencyKey` (Optional)
### `facebook_posts_comments_hide`

Hide a Facebook comment

- Scope: `facebook:write`
- REST: `POST /api/v1/facebook/posts/comments/hide`
- Params: `channelId` (Required), `externalCommentId` (Required), `idempotencyKey` (Optional)
