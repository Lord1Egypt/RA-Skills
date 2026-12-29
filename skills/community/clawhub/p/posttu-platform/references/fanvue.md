# Fanvue Platform API Reference

Manage Fanvue creator accounts: profile, posts, chat messaging, insights, tools, media, vault, collections and fans.

These tools act on a **connected Fanvue channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected Fanvue channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`fanvue:read` for reads, `fanvue:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (103)

## Account

### `fanvue_account_me`

Get the authenticated Fanvue creator profile

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/account/me`
- Params: `channelId` (Required)
### `fanvue_account_overview`

Get a Fanvue account overview

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/account/overview`
- Params: `channelId` (Required)
### `fanvue_account`

Get the Fanvue account record

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/account`
- Params: `channelId` (Required)
### `fanvue_account_health`

Get Fanvue account health

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/account/health`
- Params: `channelId` (Required)
### `fanvue_account_warnings`

List Fanvue account warnings

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/account/warnings`
- Params: `channelId` (Required), `page` (Optional), `size` (Optional)
### `fanvue_account_media_flagged`

List flagged Fanvue media

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/account/media/flagged`
- Params: `channelId` (Required), `page` (Optional), `size` (Optional), `status` (Optional)
### `fanvue_fans_block`

Block a Fanvue user

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/fans/block`
- Params: `channelId` (Required), `userId` (Required), `idempotencyKey` (Optional)
### `fanvue_fans_unblock`

Unblock a Fanvue user

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/fans/unblock`
- Params: `channelId` (Required), `userId` (Required), `idempotencyKey` (Optional)
### `fanvue_fans_mute`

Mute a Fanvue user

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/fans/mute`
- Params: `channelId` (Required), `userId` (Required), `idempotencyKey` (Optional)
### `fanvue_fans_unmute`

Unmute a Fanvue user

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/fans/unmute`
- Params: `channelId` (Required), `userId` (Required), `idempotencyKey` (Optional)
### `fanvue_subscriptions_price`

Update the Fanvue subscription price

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/subscriptions/price`
- Params: `channelId` (Required), `idempotencyKey` (Optional)
### `fanvue_conversations_unread_count`

Get unread Fanvue counts

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/conversations/unread-count`
- Params: `channelId` (Required)
### `fanvue_account_notifications`

List Fanvue notifications

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/account/notifications`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional), `eventType` (Optional)

## Fans

### `fanvue_subscribers`

List Fanvue subscribers

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/subscribers`
- Params: `channelId` (Required), `page` (Optional), `size` (Optional)
### `fanvue_subscribers_get`

Get a Fanvue subscriber

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/subscribers/item`
- Params: `channelId` (Required), `userUuid` (Required)
### `fanvue_followers`

List Fanvue followers

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/followers`
- Params: `channelId` (Required), `page` (Optional), `size` (Optional)
### `fanvue_subscribers_online`

User subscribers online

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/subscribers/online`
- Params: `channelId` (Required), `creatorUserUuid` (Required), `limit` (Optional), `subscriberUuids` (Optional)
### `fanvue_fans_blocked`

User blocked

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/fans/blocked`
- Params: `channelId` (Required), `creatorUserUuid` (Required), `page` (Optional), `size` (Optional)

## Posts

### `fanvue_posts_create`

Create a Fanvue post

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/posts/create`
- Params: `channelId` (Required), `text` (Optional), `mediaUuids` (Optional), `audience` (Required), `price` (Optional), `publishAt` (Optional), `idempotencyKey` (Optional)
### `fanvue_posts_comments_create`

Comment on a Fanvue post

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/posts/comments/create`
- Params: `channelId` (Required), `postUuid` (Required), `text` (Required), `idempotencyKey` (Optional)
### `fanvue_posts_comments_delete`

Delete a Fanvue post comment

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/posts/comments/delete`
- Params: `channelId` (Required), `postId` (Required), `externalCommentId` (Required), `idempotencyKey` (Optional)
### `fanvue_posts_list`

List Fanvue posts

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/posts`
- Params: `channelId` (Required), `page` (Optional), `size` (Optional)
### `fanvue_posts_get`

Posts get

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/posts/item`
- Params: `channelId` (Required), `creatorUserUuid` (Required), `uuid` (Required)
### `fanvue_posts_delete`

Posts delete

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/posts/delete`
- Params: `channelId` (Required), `uuid` (Required), `idempotencyKey` (Optional)
### `fanvue_posts_update`

Posts update

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/posts/update`
- Params: `channelId` (Required), `uuid` (Required), `idempotencyKey` (Optional)
### `fanvue_posts_pin`

Posts pin

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/posts/pin`
- Params: `channelId` (Required), `uuid` (Required), `idempotencyKey` (Optional)
### `fanvue_posts_unpin`

Posts unpin

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/posts/unpin`
- Params: `channelId` (Required), `uuid` (Required), `idempotencyKey` (Optional)
### `fanvue_posts_repost`

Posts repost

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/posts/repost`
- Params: `channelId` (Required), `uuid` (Required), `idempotencyKey` (Optional)
### `fanvue_posts_comments`

Posts comments

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/posts/comments`
- Params: `channelId` (Required), `creatorUserUuid` (Required), `uuid` (Required), `page` (Optional), `size` (Optional)
### `fanvue_posts_likes`

Posts likes

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/posts/likes`
- Params: `channelId` (Required), `uuid` (Required), `page` (Optional), `size` (Optional)
### `fanvue_posts_tips`

Posts tips

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/posts/tips`
- Params: `channelId` (Required), `uuid` (Required), `page` (Optional), `size` (Optional)

## Chat

### `fanvue_conversations_list`

List Fanvue chats

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/conversations`
- Params: `channelId` (Required), `page` (Optional), `size` (Optional)
### `fanvue_conversations_messages`

List Fanvue chat messages. POST may mark the conversation as read. Use GET on this path to preserve unread state.

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/conversations/messages`
- Params: `channelId` (Required), `userUuid` (Required), `page` (Optional), `size` (Optional)
### `fanvue_conversations_message_send`

Send a Fanvue direct message

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/conversations/message/send`
- Params: `channelId` (Required), `chatId` (Required), `messageData` (Required), `idempotencyKey` (Optional)
### `fanvue_conversations_read`

Mark a Fanvue chat as read

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/conversations/read`
- Params: `channelId` (Required), `userId` (Required), `idempotencyKey` (Optional)
### `fanvue_conversations_unread`

Mark a Fanvue chat as unread

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/conversations/unread`
- Params: `channelId` (Required), `userId` (Required), `idempotencyKey` (Optional)
### `fanvue_conversations_create`

Create a Fanvue chat

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/conversations/create`
- Params: `channelId` (Required), `idempotencyKey` (Optional)
### `fanvue_conversations_get`

Get a Fanvue chat

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/conversations/item`
- Params: `channelId` (Required), `userUuid` (Required)
### `fanvue_conversations_message_get`

Get a Fanvue chat message

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/conversations/message/item`
- Params: `channelId` (Required), `userUuid` (Required), `messageUuid` (Required)
### `fanvue_conversations_message_delete`

Delete a Fanvue chat message

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/conversations/message/delete`
- Params: `channelId` (Required), `userUuid` (Required), `messageUuid` (Required), `idempotencyKey` (Optional)
### `fanvue_conversations_messages_batch`

Batch-fetch Fanvue chat messages

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/conversations/messages/batch`
- Params: `channelId` (Required), `chatUuids` (Required), `sinceMessageUuid` (Optional), `limit` (Optional)
### `fanvue_conversations_message_media`

Get Fanvue chat message media

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/conversations/message/media`
- Params: `channelId` (Required), `userUuid` (Required), `messageUuid` (Required), `mediaUuids` (Required), `variants` (Optional)
### `fanvue_conversations_media`

List Fanvue chat media

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/conversations/media`
- Params: `channelId` (Required), `userUuid` (Required), `cursor` (Optional), `mediaType` (Optional), `limit` (Optional)
### `fanvue_conversations_messages_statuses`

List Fanvue message statuses

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/conversations/messages/statuses`
- Params: `channelId` (Required), `userUuids` (Required)
### `fanvue_conversations_typing`

Send a Fanvue typing indicator

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/conversations/typing`
- Params: `channelId` (Required), `userUuid` (Required), `idempotencyKey` (Optional)
### `fanvue_broadcasts_list`

List Fanvue mass messages

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/broadcasts`
- Params: `channelId` (Required), `page` (Optional), `size` (Optional), `includeDeleted` (Optional)
### `fanvue_broadcasts_update`

Update a Fanvue mass message

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/broadcasts/update`
- Params: `channelId` (Required), `messageUuid` (Required), `idempotencyKey` (Optional)
### `fanvue_broadcasts_delete`

Delete a Fanvue mass message

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/broadcasts/delete`
- Params: `channelId` (Required), `messageUuid` (Required), `idempotencyKey` (Optional)

## Insights

### `fanvue_earnings`

List Fanvue earnings

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/earnings`
- Params: `channelId` (Required), `startDate` (Optional), `endDate` (Optional), `source` (Optional), `transactionOrderIds` (Optional), `cursor` (Optional), `size` (Optional)
### `fanvue_earnings_percentile`

Insights earnings percentile

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/earnings/percentile`
- Params: `channelId` (Required)
### `fanvue_fans_bulk`

Insights fans bulk

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/fans/bulk`
- Params: `channelId` (Required), `fanUuids` (Required)
### `fanvue_fans_batch`

Insights fans batch

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/fans/batch`
- Params: `channelId` (Required), `userUuids` (Required)
### `fanvue_fans_profiles_batch`

Insights fans profiles batch

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/fans/profiles/batch`
- Params: `channelId` (Required), `userUuids` (Required)
### `fanvue_fans_retention`

Insights fans retention

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/fans/retention`
- Params: `channelId` (Required), `periods` (Optional)
### `fanvue_earnings_spending`

List Fanvue spending

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/earnings/spending`
- Params: `channelId` (Required), `startDate` (Optional), `endDate` (Optional), `source` (Optional), `cursor` (Optional), `size` (Optional), `fanUuid` (Optional)
### `fanvue_subscribers_insights`

Insights subscribers

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/subscribers/insights`
- Params: `channelId` (Required), `startDate` (Optional), `endDate` (Optional), `cursor` (Optional), `size` (Optional)
### `fanvue_subscribers_top_spenders`

List top Fanvue spenders

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/subscribers/top-spenders`
- Params: `channelId` (Required), `startDate` (Optional), `endDate` (Optional), `page` (Optional), `size` (Optional)
### `fanvue_subscribers_unsubscribe_reasons`

Insights subscribers unsubscribe reasons

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/subscribers/unsubscribe-reasons`
- Params: `channelId` (Required), `periodStart` (Optional)
### `fanvue_earnings_summary`

Get a Fanvue earnings summary

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/earnings/summary`
- Params: `channelId` (Required), `creatorUserUuid` (Required), `startDate` (Optional), `endDate` (Optional), `granularity` (Optional), `timezone` (Optional)
### `fanvue_fans_insights`

Get insights for one Fanvue fan

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/fans/insights`
- Params: `channelId` (Required), `creatorUserUuid` (Required), `userUuid` (Required)

## Tools

### `fanvue_templates_create`

Tools template create

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/templates/create`
- Params: `channelId` (Required), `idempotencyKey` (Optional)
### `fanvue_templates_get`

Tools template get

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/templates/item`
- Params: `channelId` (Required), `templateUuid` (Required)
### `fanvue_templates_list`

Tools template list

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/templates/list`
- Params: `channelId` (Required), `page` (Optional), `size` (Optional), `folderName` (Optional)
### `fanvue_templates_delete`

Tools template delete

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/templates/delete`
- Params: `channelId` (Required), `templateUuid` (Required), `idempotencyKey` (Optional)
### `fanvue_templates_folders`

Tools template folders

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/templates/folders`
- Params: `channelId` (Required), `page` (Optional), `size` (Optional)
### `fanvue_automations`

Tools automations

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/automations`
- Params: `channelId` (Required)
### `fanvue_automations_upsert`

Tools automations upsert

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/automations/upsert`
- Params: `channelId` (Required), `trigger` (Required), `idempotencyKey` (Optional)
### `fanvue_automations_delete`

Tools automations delete

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/automations/delete`
- Params: `channelId` (Required), `trigger` (Required), `idempotencyKey` (Optional)
### `fanvue_lists_create`

Tools lists create

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/lists/create`
- Params: `channelId` (Required), `idempotencyKey` (Optional)
### `fanvue_lists`

Tools lists

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/lists`
- Params: `channelId` (Required), `page` (Optional), `size` (Optional), `search` (Optional)
### `fanvue_lists_update`

Tools lists update

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/lists/update`
- Params: `channelId` (Required), `uuid` (Required), `idempotencyKey` (Optional)
### `fanvue_lists_delete`

Tools lists delete

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/lists/delete`
- Params: `channelId` (Required), `uuid` (Required), `idempotencyKey` (Optional)
### `fanvue_lists_members`

Tools lists members

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/lists/members`
- Params: `channelId` (Required), `uuid` (Required), `page` (Optional), `size` (Optional)
### `fanvue_lists_members_add`

Tools lists members add

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/lists/members/add`
- Params: `channelId` (Required), `uuid` (Required), `idempotencyKey` (Optional)
### `fanvue_lists_members_remove`

Tools lists members remove

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/lists/members/remove`
- Params: `channelId` (Required), `uuid` (Required), `userUuid` (Required), `idempotencyKey` (Optional)
### `fanvue_lists_smart`

Tools smart lists

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/lists/smart`
- Params: `channelId` (Required)
### `fanvue_lists_smart_members`

Tools smart lists members

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/lists/smart/members`
- Params: `channelId` (Required), `uuid` (Required), `page` (Optional), `size` (Optional)

## Media

### `fanvue_media_get`

Get Fanvue media

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/media/get`
- Params: `channelId` (Required), `uuid` (Required), `purchasedBy` (Optional), `variants` (Optional)
### `fanvue_media_delete`

Media delete

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/media/delete`
- Params: `channelId` (Required), `uuid` (Required), `idempotencyKey` (Optional)
### `fanvue_media_update`

Media update

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/media/update`
- Params: `channelId` (Required), `uuid` (Required), `idempotencyKey` (Optional)
### `fanvue_media_entitled`

Check Fanvue media entitlement

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/media/entitled`
- Params: `channelId` (Required), `uuid` (Required), `consumerId` (Required), `variants` (Optional)
### `fanvue_media_grant`

Media grant

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/media/grant`
- Params: `channelId` (Required), `uuid` (Required), `idempotencyKey` (Optional)
### `fanvue_media_upload_sessions_create`

Media upload session create

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/media/upload-sessions/create`
- Params: `channelId` (Required), `creatorUserUuid` (Required), `idempotencyKey` (Optional)
### `fanvue_media_upload_sessions_complete`

Media upload session complete

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/media/upload-sessions/complete`
- Params: `channelId` (Required), `creatorUserUuid` (Required), `uploadId` (Required), `idempotencyKey` (Optional)
### `fanvue_media_upload_sessions_part_url`

Media upload session part url

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/media/upload-sessions/part-url`
- Params: `channelId` (Required), `creatorUserUuid` (Required), `uploadId` (Required), `partNumber` (Required)
### `fanvue_media_links_create`

Media links create

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/media/links/create`
- Params: `channelId` (Required), `idempotencyKey` (Optional)
### `fanvue_media_links`

Media links

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/media/links`
- Params: `channelId` (Required)
### `fanvue_media_links_delete`

Media links delete

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/media/links/delete`
- Params: `channelId` (Required), `uuid` (Required), `idempotencyKey` (Optional)
### `fanvue_media_links_purchase_status`

Media links purchase status

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/media/links/purchase-status`
- Params: `channelId` (Required), `uuid` (Required)

## Vault

### `fanvue_vault`

List Fanvue vault folders

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/vault`
- Params: `channelId` (Required), `page` (Optional), `size` (Optional), `mediaName` (Optional)
### `fanvue_vault_media`

List Fanvue vault folder media. Send channelId and a nonempty folder name in the name field of the JSON body. Keep private folder names out of URLs.

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/vault/media`
- Params: `channelId` (Required), `page` (Optional), `size` (Optional), `mediaType` (Optional), `name` (Required), `startDate` (Optional), `endDate` (Optional), `variants` (Optional), `sort` (Optional), `order` (Optional)
### `fanvue_vault_media_bulk`

Bulk-fetch Fanvue vault media

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/vault/media/bulk`
- Params: `channelId` (Required), `ids` (Required), `variants` (Optional)
### `fanvue_vault_folders_create`

Create a Fanvue vault folder

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/vault/folders/create`
- Params: `channelId` (Required), `name` (Required), `idempotencyKey` (Optional)
### `fanvue_vault_folders_get`

Vault folder get

- Scope: `fanvue:read`
- REST: `POST /api/v1/fanvue/vault/folders/get`
- Params: `channelId` (Required), `folderName` (Required)
### `fanvue_vault_folders_rename`

Vault folder rename

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/vault/folders/rename`
- Params: `channelId` (Required), `folderName` (Required), `idempotencyKey` (Optional)
### `fanvue_vault_folders_delete`

Vault folder delete

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/vault/folders/delete`
- Params: `channelId` (Required), `folderName` (Required), `idempotencyKey` (Optional)
### `fanvue_vault_folders_media_attach`

Vault folder media attach

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/vault/folders/media/attach`
- Params: `channelId` (Required), `folderName` (Required), `idempotencyKey` (Optional)
### `fanvue_vault_folders_media_detach`

Vault folder media detach

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/vault/folders/media/detach`
- Params: `channelId` (Required), `folderName` (Required), `mediaUuid` (Required), `idempotencyKey` (Optional)
### `fanvue_vault_folders_media_update`

Vault folder media update

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/vault/folders/media/update`
- Params: `channelId` (Required), `folderName` (Required), `mediaUuid` (Required), `idempotencyKey` (Optional)

## Collections

### `fanvue_collections`

List Fanvue collections

- Scope: `fanvue:read`
- REST: `GET /api/v1/fanvue/collections`
- Params: `channelId` (Required)
### `fanvue_collections_create`

Collections create

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/collections/create`
- Params: `channelId` (Required), `idempotencyKey` (Optional)
### `fanvue_collections_rename`

Collections rename

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/collections/rename`
- Params: `channelId` (Required), `uuid` (Required), `idempotencyKey` (Optional)
### `fanvue_collections_delete`

Collections delete

- Scope: `fanvue:write`
- REST: `POST /api/v1/fanvue/collections/delete`
- Params: `channelId` (Required), `uuid` (Required), `idempotencyKey` (Optional)
