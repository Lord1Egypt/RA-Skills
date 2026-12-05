# Fansly Platform API Reference

Manage Fansly creator accounts: profile, posts, media, walls, messaging, fans, subscriptions, wallet, earnings and analytics.

These tools act on a **connected Fansly channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected Fansly channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`fansly:read` for reads, `fansly:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (81)

## Account

### `fansly_account_me`

Get the authenticated Fansly creator profile. Returns the Fansly profile of the authenticated creator for the given channel, including username, display name, follower and subscriber counts.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/account/me`
- Params: `channelId` (Required)
### `fansly_tip_goals`

List Fansly tip goals. Fetches the creator's tip goals, or a single goal by ID.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/tip-goals`
- Params: `channelId` (Required), `id` (Optional)
### `fansly_tip_goals_create`

Create a Fansly tip goal. Creates a new tip goal for the channel.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/tip-goals/create`
- Params: `channelId` (Required), `label` (Required), `goalAmount` (Required), `description` (Optional), `hideAmounts` (Optional), `currentAmount` (Optional), `status` (Optional)
### `fansly_fans_block`

Block a Fansly user. Blocks a Fansly user for the channel.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/fans/block`
- Params: `channelId` (Required), `userId` (Required), `username` (Optional)
### `fansly_fans_unblock`

Unblock a Fansly user. Removes a block for a Fansly user.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/fans/unblock`
- Params: `channelId` (Required), `userId` (Required), `username` (Optional)
### `fansly_fans_mute`

Mute a Fansly user. Mutes a Fansly user for the channel.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/fans/mute`
- Params: `channelId` (Required), `userId` (Required), `username` (Optional)
### `fansly_fans_unmute`

Unmute a Fansly user. Removes a mute for a Fansly user.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/fans/unmute`
- Params: `channelId` (Required), `userId` (Required), `username` (Optional)
### `fansly_fans_vip`

Mark a Fansly user as VIP. Marks a Fansly user as VIP for the channel.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/fans/vip`
- Params: `channelId` (Required), `userId` (Required), `username` (Optional)
### `fansly_fans_unvip`

Remove VIP from a Fansly user. Removes the VIP mark from a Fansly user.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/fans/unvip`
- Params: `channelId` (Required), `userId` (Required), `username` (Optional)
### `fansly_fans_report`

Report a Fansly user. Reports a Fansly user with a message and reason.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/fans/report`
- Params: `channelId` (Required), `userId` (Required), `message` (Required), `reason` (Required), `postId` (Optional)
### `fansly_followers`

List Fansly followers. Lists the creator's Fansly followers.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/followers`
- Params: `channelId` (Required), `before` (Optional), `after` (Optional), `limit` (Optional), `offset` (Optional), `lastSeenAfter` (Optional), `search` (Optional)

## Posts

### `fansly_posts_delete`

Delete a Fansly post. Deletes a Fansly post and marks it deleted in the workspace.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/posts/delete`
- Params: `channelId` (Required), `postId` (Required)
### `fansly_posts_list`

List Fansly posts. Lists the channel's posts with normalized text, media URLs and engagement stats.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/posts/list`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)
### `fansly_posts_comments_create`

Create a Fansly post comment. Creates a comment or reply on a Fansly post with optional media and locked text.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/posts/comments/create`
- Params: `channelId` (Required), `externalCommentId` (Optional), `externalPostId` (Optional), `messageData` (Required), `whitelist` (Optional)
### `fansly_posts_comments_delete`

Delete a Fansly post comment. Deletes a comment on a Fansly post.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/posts/comments/delete`
- Params: `channelId` (Required), `externalCommentId` (Required), `externalPostId` (Optional)
### `fansly_posts_edit`

Edit a Fansly post. Edits an existing Fansly post. Requires the post id; every other field is optional.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/posts/edit`
- Params: `channelId` (Required), `id` (Required), `content` (Optional), `wallIds` (Optional), `pinWallIds` (Optional), `attachments` (Optional), `scheduledFor` (Optional), `expiresAt` (Optional), `fypFlags` (Optional), `inReplyTo` (Optional), `quotedPostId` (Optional), `pinned` (Optional), `postReplyPermissionFlags` (Optional), `price` (Optional)
### `fansly_posts_reply_create`

Create a Fansly post reply. Creates a reply on a Fansly post. `inReplyTo` is the id of the post being replied to.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/posts/reply/create`
- Params: `channelId` (Required), `id` (Optional), `content` (Optional), `wallIds` (Optional), `pinWallIds` (Optional), `attachments` (Optional), `scheduledFor` (Optional), `expiresAt` (Optional), `fypFlags` (Optional), `inReplyTo` (Required), `quotedPostId` (Optional), `pinned` (Optional), `postReplyPermissionFlags` (Optional), `price` (Optional)
### `fansly_posts_schedule`

Schedule a Fansly post. Schedules a Fansly post. `scheduledFor` is a unix timestamp in seconds.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/posts/schedule`
- Params: `channelId` (Required), `id` (Optional), `content` (Optional), `wallIds` (Optional), `pinWallIds` (Optional), `attachments` (Optional), `scheduledFor` (Optional), `expiresAt` (Optional), `fypFlags` (Optional), `inReplyTo` (Optional), `quotedPostId` (Optional), `pinned` (Optional), `postReplyPermissionFlags` (Optional), `price` (Optional)
### `fansly_posts_scheduled_list`

List scheduled Fansly posts. Lists all scheduled posts for the channel.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/posts/scheduled/list`
- Params: `channelId` (Required)
### `fansly_posts_scheduled_cancel`

Cancel a scheduled Fansly post. Cancels a scheduled post by ID.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/posts/scheduled/cancel`
- Params: `channelId` (Required), `postId` (Required)
### `fansly_posts_timeline_home`

Get the Fansly home timeline. Fetches the home timeline with mode and time-window cursors.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/posts/timeline/home`
- Params: `channelId` (Required), `mode` (Optional), `before` (Optional), `after` (Optional)
### `fansly_posts_timeline_list`

Get a Fansly list timeline. Fetches the timeline of a Fansly list with time-window cursors.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/posts/timeline/list`
- Params: `channelId` (Required), `listId` (Required), `before` (Optional), `after` (Optional)
### `fansly_posts_like`

Like a Fansly post. Likes a Fansly post.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/posts/like`
- Params: `channelId` (Required), `postId` (Required)
### `fansly_posts_unlike`

Unlike a Fansly post. Removes a like from a Fansly post.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/posts/unlike`
- Params: `channelId` (Required), `postId` (Required)

## Media

### `fansly_vault`

List Fansly media vaults. Fetches the media vault albums of the channel.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/vault`
- Params: `channelId` (Required)
### `fansly_vault_folders`

List Fansly vault album media. Fetches media inside a vault album with media type filter, search and time-window pagination.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/vault/folders`
- Params: `channelId` (Required), `vaultId` (Required), `params` (Optional)
### `fansly_media_get`

Get Fansly media by IDs. Fetches Fansly media items for the given media IDs.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/media/get`
- Params: `channelId` (Required), `ids` (Required)
### `fansly_media_delete`

Delete Fansly media. Deletes a media item by ID.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/media/delete`
- Params: `channelId` (Required), `mediaId` (Required)
### `fansly_vault_folders_create`

Create a Fansly vault album. Creates a vault album; the payload is forwarded to the Fansly API.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/vault/folders/create`
- Params: `channelId` (Required), `name` (Required), `description` (Optional), `mediaIds` (Optional)

## Walls

### `fansly_walls`

List Fansly walls. Fetches the profile walls of the channel, optionally correlated to posts.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/walls`
- Params: `channelId` (Required), `correlationPostIds` (Optional)
### `fansly_walls_create`

Create a Fansly wall. Creates a profile wall on the channel.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/walls/create`
- Params: `channelId` (Required), `name` (Required), `description` (Optional), `defaultWall` (Optional), `mainWall` (Optional), `private` (Optional), `pos` (Optional)
### `fansly_walls_order`

Reorder Fansly walls. Updates the display order of the creator's walls.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/walls/order`
- Params: `channelId` (Required), `wallOrder` (Required)
### `fansly_walls_delete`

Delete a Fansly wall. Deletes a profile wall by ID.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/walls/delete`
- Params: `channelId` (Required), `wallId` (Required)
### `fansly_walls_posts_add`

Add a post to Fansly walls. Adds a post to one or more walls.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/walls/posts/add`
- Params: `channelId` (Required), `postId` (Required), `wallIds` (Required)
### `fansly_walls_posts_remove`

Remove a post from a Fansly wall. Removes a post from a wall.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/walls/posts/remove`
- Params: `channelId` (Required), `postId` (Required), `wallId` (Required)

## Messaging

### `fansly_conversations_unread_count`

Get unread Fansly messages. Fetches unread message interactions and the unread count for the channel.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/conversations/unread-count`
- Params: `channelId` (Required), `limit` (Optional), `before` (Optional), `after` (Optional), `groupId` (Optional), `ngsw-bypass` (Optional)
### `fansly_conversations_messages_ack`

Acknowledge Fansly messages. Marks messages as delivered (type 1) or read (type 2) for the given message IDs.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/conversations/messages/ack`
- Params: `channelId` (Required), `type` (Optional), `messageIds` (Required)
### `fansly_conversations_messages`

List Fansly conversations. Lists messaging conversations with search, tier, list and pagination filters.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/conversations/messages`
- Params: `channelId` (Required), `limit` (Optional), `offset` (Optional), `sortOrder` (Optional), `subscriptionTierId` (Optional), `listIds` (Optional), `search` (Optional), `ngsw-bypass` (Optional), `flags` (Optional)
### `fansly_conversations_message`

Get Fansly chat messages. Fetches the message history of a chat group with cursor pagination.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/conversations/message`
- Params: `channelId` (Required), `limit` (Optional), `before` (Optional), `after` (Optional), `groupId` (Optional), `ngsw-bypass` (Optional)
### `fansly_conversations_typing`

Announce typing in a Fansly chat. Sends a typing indicator for a chat group.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/conversations/typing`
- Params: `channelId` (Required), `groupId` (Required)
### `fansly_conversations_message_send`

Send a Fansly direct message. Sends a direct message in a chat group with optional media, locked text and whitelisted accounts.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/conversations/message/send`
- Params: `channelId` (Required), `chatId` (Required), `messageData` (Required), `whitelist` (Optional)
### `fansly_conversations_message_delete`

Delete a Fansly message. Deletes a sent message by ID.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/conversations/message/delete`
- Params: `channelId` (Required), `messageId` (Required)
### `fansly_conversations_message_get`

Get a Fansly message. Fetches a single message by ID.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/conversations/message/get`
- Params: `channelId` (Required), `messageId` (Required)
### `fansly_conversations_messages_batch`

Get Fansly messages in batch. Fetches multiple messages by IDs.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/conversations/messages/batch`
- Params: `channelId` (Required), `messageIds` (Required)
### `fansly_conversations_message_unlock`

Unlock a Fansly message. Unlocks a locked (paywalled) message using wallet funds.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/conversations/message/unlock`
- Params: `channelId` (Required), `messageId` (Required)
### `fansly_conversations_message_like`

Like a Fansly message. Creates a reaction on a message.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/conversations/message/like`
- Params: `channelId` (Required), `messageId` (Required), `type` (Optional)
### `fansly_conversations_message_unlike`

Unlike a Fansly message. Removes a reaction from a message.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/conversations/message/unlike`
- Params: `channelId` (Required), `messageId` (Required), `type` (Optional)
### `fansly_conversations_typing_announce`

Announce typing in a Fansly group. Announces typing activity in a messaging group.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/conversations/typing/announce`
- Params: `channelId` (Required), `groupId` (Required)
### `fansly_broadcasts_list`

List scheduled Fansly broadcasts. Lists scheduled broadcast messages.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/broadcasts/list`
- Params: `channelId` (Required)
### `fansly_broadcasts_update`

Edit a scheduled Fansly broadcast. Edits a scheduled broadcast; the payload is forwarded to the Fansly API.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/broadcasts/update`
- Params: `channelId` (Required), `broadcastId` (Required), `type` (Optional), `attachments` (Optional), `likes` (Optional), `content` (Optional), `scheduledFor` (Optional), `inReplyTo` (Optional)
### `fansly_broadcasts_cancel`

Cancel a scheduled Fansly broadcast. Cancels a scheduled broadcast by ID.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/broadcasts/cancel`
- Params: `channelId` (Required), `broadcastId` (Required)

## Fans

### `fansly_subscribers`

List Fansly subscribers. Lists the channel's subscribers with search, tier and list filters.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/subscribers`
- Params: `channelId` (Required), `limit` (Optional), `offset` (Optional), `query` (Optional), `tierId` (Optional), `listIds` (Optional)
### `fansly_subscribers_details`

Get Fansly subscriber details. Fetches details for a specific subscriber.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/subscribers/details`
- Params: `channelId` (Required), `subscriberId` (Required)
### `fansly_subscribers_update`

Update a Fansly subscriber. Updates a subscriber's properties; extra fields are forwarded to the Fansly API.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/subscribers/update`
- Params: `channelId` (Required), `subscriberId` (Required), `notes` (Optional)
### `fansly_fans_notes_create`

Create a Fansly subscriber note. Creates a private note on a subscriber.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/fans/notes/create`
- Params: `channelId` (Required), `contentId` (Required), `contentType` (Required), `note` (Required), `title` (Required)
### `fansly_fans_notes_delete`

Delete a Fansly subscriber note. Deletes a private note from a subscriber.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/fans/notes/delete`
- Params: `channelId` (Required), `accountId` (Required), `contentId` (Required), `contentType` (Required), `title` (Required), `note` (Required), `id` (Required)
### `fansly_lists_members_add`

Add a subscriber to a Fansly list. Adds a subscriber to one of the creator's lists.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/lists/members/add`
- Params: `channelId` (Required), `listId` (Required), `subscriberId` (Required)
### `fansly_lists_members_remove`

Remove a subscriber from a Fansly list. Removes a subscriber from one of the creator's lists.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/lists/members/remove`
- Params: `channelId` (Required), `listId` (Required), `subscriberId` (Required)

## Subscriptions

### `fansly_subscriptions_active`

List Fansly subscriptions. Lists subscriptions owned by the creator, paginated.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/subscriptions/active`
- Params: `channelId` (Required), `limit` (Optional), `offset` (Optional)
### `fansly_subscribers_lists`

List Fansly subscriber lists. Lists the creator's subscriber lists.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/subscribers/lists`
- Params: `channelId` (Required)
### `fansly_subscriptions_tiers`

List Fansly subscription tiers. Fetches the channel's subscription tiers.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/subscriptions/tiers`
- Params: `channelId` (Required)
### `fansly_subscriptions_tiers_create`

Create a Fansly subscription tier. Creates a subscription tier; the payload is forwarded to the Fansly API.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/subscriptions/tiers/create`
- Params: `channelId` (Required), `name` (Required), `price` (Required), `color` (Optional), `benefits` (Optional), `maxSubscribers` (Optional)
### `fansly_subscriptions_tiers_edit`

Edit a Fansly subscription tier. Edits a subscription tier; the payload is forwarded to the Fansly API.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/subscriptions/tiers/edit`
- Params: `channelId` (Required), `tierId` (Required), `name` (Optional), `price` (Optional), `color` (Optional), `benefits` (Optional), `maxSubscribers` (Optional)
### `fansly_subscriptions_tiers_delete`

Delete a Fansly subscription tier. Deletes a subscription tier by ID.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/subscriptions/tiers/delete`
- Params: `channelId` (Required), `subscriptionTierId` (Required)

## Wallet

### `fansly_wallet`

Get the Fansly wallet. Fetches the creator's default wallet balance.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/wallet`
- Params: `channelId` (Required)
### `fansly_wallet_list`

List Fansly wallets. Fetches all wallets of the creator.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/wallet/list`
- Params: `channelId` (Required)
### `fansly_wallet_transactions`

List Fansly wallet transactions. Fetches wallet transaction history for a date range with pagination.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/wallet/transactions`
- Params: `channelId` (Required), `before` (Optional), `after` (Optional), `limit` (Optional), `offset` (Optional)
### `fansly_wallet_refund`

Refund a Fansly transaction. Refunds a wallet transaction.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/wallet/refund`
- Params: `channelId` (Required), `transactionId` (Required)

## Earnings

### `fansly_earnings_summary`

Get Fansly earnings summary. Fetches the creator's earnings summary.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/earnings/summary`
- Params: `channelId` (Required)
### `fansly_earnings_transactions`

List Fansly earnings transactions. Fetches earnings transaction history for a date range with pagination.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/earnings/transactions`
- Params: `channelId` (Required), `before` (Optional), `after` (Optional), `limit` (Optional), `offset` (Optional)
### `fansly_earnings_stats`

Get Fansly earnings stats. Fetches historical earnings stats for a date range.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/earnings/stats`
- Params: `channelId` (Required), `before` (Optional), `after` (Optional)
### `fansly_earnings_stats_monthly`

Get Fansly monthly earnings stats. Fetches monthly-aggregated earnings stats for a date range.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/earnings/stats/monthly`
- Params: `channelId` (Required), `before` (Optional), `after` (Optional)

## Analytics

### `fansly_analytics`

Query Fansly analytics. Runs a Fansly analytics dataset query for post, profile or income analytics.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/analytics`
- Params: `channelId` (Required), `type` (Required), `id` (Optional), `args` (Required)
### `fansly_analytics_media_offer`

Get Fansly media offer stats. Fetches media offer interaction stats; the payload is forwarded to the Fansly API.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/analytics/media-offer`
- Params: `channelId` (Required), `mediaOfferId` (Required), `afterDate` (Required), `beforeDate` (Required), `period` (Optional)
### `fansly_analytics_media_offer_new`

Get Fansly media offer stats (new). Fetches media offer interaction stats from the new dataset.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/analytics/media-offer/new`
- Params: `channelId` (Required), `mediaOfferId` (Required), `afterDate` (Required), `beforeDate` (Required), `period` (Optional)
### `fansly_analytics_broadcast`

Get Fansly broadcast stats. Fetches statistics for a broadcast message.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/analytics/broadcast`
- Params: `channelId` (Required), `broadcastId` (Required)
### `fansly_analytics_media`

Get Fansly media stats. Fetches statistics for a media item.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/analytics/media`
- Params: `channelId` (Required), `mediaId` (Required)

## Lists

### `fansly_lists`

List Fansly account lists. Fetches the creator's custom account lists, optionally for one item.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/lists`
- Params: `channelId` (Required), `itemId` (Optional)
### `fansly_lists_create`

Create a Fansly list. Creates a custom account list.

- Scope: `fansly:write`
- REST: `POST /api/v1/fansly/lists/create`
- Params: `channelId` (Required), `name` (Required), `description` (Optional)
### `fansly_fans_search`

Search Fansly users. Searches Fansly users globally by query.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/fans/search`
- Params: `channelId` (Required), `query` (Optional), `q` (Optional), `type` (Optional)
### `fansly_fans_search_account`

Search Fansly users in account interactions. Searches Fansly users within the channel's account interactions.

- Scope: `fansly:read`
- REST: `POST /api/v1/fansly/fans/search/account`
- Params: `channelId` (Required), `query` (Optional), `q` (Optional)
