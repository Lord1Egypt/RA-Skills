# OnlyFans Platform API Reference

Manage OnlyFans creator accounts: profile, posts, media vault, chat messaging, lists, fans and subscriptions.

These tools act on a **connected OnlyFans channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected OnlyFans channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`onlyfans:read` for reads, `onlyfans:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (24)

## Account

### `onlyfans_account_me`

Get the authenticated OnlyFans creator profile. Returns the OnlyFans profile of the authenticated creator for the given channel, including username, display name, avatar and subscriber count.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/account/me`
- Params: `channelId` (Required)
### `onlyfans_subscribers_count`

Get OnlyFans subscriber counts. Returns subscriber counts for the given channel. Input is passed as query parameters (`channelId`).

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/subscribers/count`
- Params: `channelId` (Required)

## Posts

### `onlyfans_posts_get`

Get an OnlyFans post. Retrieves a single OnlyFans post by ID, including media, pricing and stats.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/posts/get`
- Params: `channelId` (Required), `postId` (Required)
### `onlyfans_posts_update`

Update an OnlyFans post. Updates the text, pricing, scheduling or media of an existing OnlyFans post.

- Scope: `onlyfans:write`
- REST: `POST /api/v1/onlyfans/posts/update`
- Params: `channelId` (Required), `id` (Required), `data` (Required)
### `onlyfans_posts_delete`

Delete an OnlyFans post. Deletes an existing OnlyFans post by ID.

- Scope: `onlyfans:write`
- REST: `POST /api/v1/onlyfans/posts/delete`
- Params: `channelId` (Required), `id` (Required)

## Media

### `onlyfans_media_get`

Get OnlyFans media by IDs. Fetches OnlyFans media items for the given media IDs.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/media/get`
- Params: `channelId` (Required), `ids` (Required)

## Vault

### `onlyfans_vault`

List OnlyFans media vaults. Lists the media vaults of the given channel with pagination and search. Accepts a single input or an array of inputs for batch retrieval across channels.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/vault`
### `onlyfans_vault_folders`

List OnlyFans vault folder media. Lists media inside a vault folder with filtering by type, sorting, search and pagination.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/vault/folders`
- Params: `offset` (Optional), `limit` (Optional), `field` (Optional), `sort` (Optional), `list` (Optional), `type` (Optional), `query` (Optional), `channelId` (Required)

## Conversations

### `onlyfans_conversations`

List OnlyFans conversations. Lists active chats for the channel with hydrated participant profiles, pagination and unread/priority filters.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/conversations`
- Params: `channelId` (Required), `offset` (Optional), `limit` (Optional), `query` (Optional), `skip_users` (Optional), `view` (Optional), `filter` (Optional), `list_id` (Optional), `order` (Optional)
### `onlyfans_conversations_inbox`

Get the OnlyFans inbox overview. Returns the channel's inbox, including active chats and unread state.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/conversations/inbox`
- Params: `channelId` (Required)
### `onlyfans_conversations_messages`

Get OnlyFans conversation messages. Fetches the message history of a single chat conversation, paginated.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/conversations/messages`
- Params: `channelId` (Required), `chatUserId` (Required), `limit` (Optional), `order` (Optional), `id` (Optional), `skip_users` (Optional)
### `onlyfans_conversations_users`

List OnlyFans conversation users. Lists fans in chat with filters for total spend, tips, subscription duration, activity and sign-up date.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/conversations/users`
- Params: `limit` (Optional), `offset` (Optional), `query` (Optional), `filter[total_spent]` (Optional), `filter[tips]` (Optional), `filter[duration]` (Optional), `filter[inactive]` (Optional), `filter[signed_up_before]` (Optional), `filter[signed_up_after]` (Optional), `filter[online]` (Optional), `filter[recommenders]` (Optional), `channelId` (Required)
### `onlyfans_conversations_message_send`

Send an OnlyFans direct message. Sends a direct message (optionally PPV with price and locked media) to a chat participant.

- Scope: `onlyfans:write`
- REST: `POST /api/v1/onlyfans/conversations/message/send`
- Params: `channelId` (Required), `platform` (Required), `messageData` (Required), `chatId` (Required), `recipientId` (Optional), `skipFollowUpCancellation` (Optional)

## Broadcasts

### `onlyfans_broadcasts`

Send an OnlyFans mass message broadcast. Sends a mass message broadcast (optionally PPV) to fans in the given lists, optionally restricted to fans currently online.

- Scope: `onlyfans:write`
- REST: `POST /api/v1/onlyfans/broadcasts`
- Params: `channelId` (Required), `text` (Optional), `price` (Optional), `mediaIds` (Optional), `previewMediaIds` (Optional), `user_lists` (Optional), `online_only` (Optional), `excluded_user_lists` (Optional), `sendMessageArgs` (Optional)

## Lists

### `onlyfans_lists`

List OnlyFans lists. Lists the creator's custom lists with pagination, search and filters.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/lists`
- Params: `offset` (Optional), `limit` (Optional), `query` (Optional), `skip_users` (Optional), `view` (Optional), `filter` (Optional), `channelId` (Required)
### `onlyfans_lists_members`

List users in OnlyFans lists. Fetches the fans belonging to the given list IDs.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/lists/members`
- Params: `ids` (Required), `channelId` (Required)
### `onlyfans_lists_members_add`

Add a fan to an OnlyFans list. Adds a fan to one of the creator's custom lists.

- Scope: `onlyfans:write`
- REST: `POST /api/v1/onlyfans/lists/members/add`
- Params: `channelId` (Required), `userId` (Required), `listId` (Required)
### `onlyfans_lists_members_remove`

Remove a fan from an OnlyFans list. Removes a fan from one of the creator's custom lists.

- Scope: `onlyfans:write`
- REST: `POST /api/v1/onlyfans/lists/members/remove`
- Params: `channelId` (Required), `userId` (Required), `listId` (Required)

## Fans

### `onlyfans_fans_update`

Update an OnlyFans fan record. Updates the CRM display name or private notice attached to a fan.

- Scope: `onlyfans:write`
- REST: `POST /api/v1/onlyfans/fans/update`
- Params: `channelId` (Required), `id` (Required), `displayName` (Optional), `notice` (Optional)
### `onlyfans_fans_blocked`

List blocked OnlyFans fans. Lists fans who have blocked the creator, with pagination.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/fans/blocked`
- Params: `channelId` (Required), `limit` (Optional), `offset` (Optional)
### `onlyfans_fans_restricted`

List restricted OnlyFans fans. Lists fans restricted by the creator, with pagination.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/fans/restricted`
- Params: `channelId` (Required), `limit` (Optional), `offset` (Optional)
### `onlyfans_fans_block`

Block an OnlyFans fan. Blocks a fan and returns the resulting blocked fans list.

- Scope: `onlyfans:write`
- REST: `POST /api/v1/onlyfans/fans/block`
- Params: `channelId` (Required), `limit` (Optional), `offset` (Optional)
### `onlyfans_fans_restrict`

Restrict an OnlyFans fan. Restricts a fan and returns the resulting restricted fans list.

- Scope: `onlyfans:write`
- REST: `POST /api/v1/onlyfans/fans/restrict`
- Params: `channelId` (Required), `limit` (Optional), `offset` (Optional)

## Subscriptions

### `onlyfans_subscriptions`

List OnlyFans subscribers. Lists subscribers (active, expired or all) with spend, tip, duration and activity filters.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/subscriptions`
- Params: `channelId` (Required), `limit` (Optional), `offset` (Optional), `format` (Optional), `type` (Optional), `more` (Optional), `filter[total_spent]` (Optional), `filter[tips]` (Optional), `filter[duration]` (Optional), `filter[inactive]` (Optional), `filter[signed_up_before]` (Optional), `filter[signed_up_after]` (Optional), `filter[online]` (Optional), `filter[recommenders]` (Optional)
