# OnlyFans Platform API Reference

Manage OnlyFans creator accounts: profile, posts, media vault, chat messaging, lists, fans and subscriptions.

These tools act on a **connected OnlyFans channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected OnlyFans channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`onlyfans:read` for reads, `onlyfans:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (29)

## Account

### `onlyfans_account_me`

Get the authenticated OnlyFans creator profile. Returns the OnlyFans profile of the authenticated creator for the given channel, including username, display name, avatar and subscriber count.

- Scope: `onlyfans:read`
- REST: `GET /api/v1/onlyfans/account/me`
- Params: `channelId` (Required)
### `onlyfans_subscribers_count`

Get OnlyFans subscriber counts. Returns subscriber counts for the given channel. Input is passed as query parameters (`channelId`).

- Scope: `onlyfans:read`
- REST: `GET /api/v1/onlyfans/subscribers/count`
- Params: `channelId` (Required)

## Posts

### `onlyfans_posts_list`

List OnlyFans posts. Returns published posts newest first. Pass tailMarker as beforePublishTime for the next page when hasMore is true. The default limit is 10.

- Scope: `onlyfans:read`
- REST: `GET /api/v1/onlyfans/posts`
- Params: `channelId` (Required), `limit` (Optional), `beforePublishTime` (Optional)
### `onlyfans_posts_scheduled_list`

List scheduled OnlyFans posts. Returns posts only for an inclusive date range. Supply filter[publishDate] and filter[publishDateEnd] as YYYY-MM-DD and filter[timeZone] as an IANA time zone. The default limit is 20.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/posts/scheduled/list`
- Params: `channelId` (Required), `filter[publishDate]` (Required), `filter[publishDateEnd]` (Required), `filter[timeZone]` (Optional), `limit` (Optional), `offset` (Optional)
### `onlyfans_schedules_calendar`

Read the OnlyFans calendar. Returns posts and chats for an inclusive date range. Use YYYY-MM-DD for both dates and the same date twice for one day. The time zone defaults to GMT. Use offset and limit to page through entries.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/schedules/calendar`
- Params: `channelId` (Required), `filter[publishDate]` (Required), `filter[publishDateEnd]` (Required), `filter[timeZone]` (Optional), `limit` (Optional), `offset` (Optional)
### `onlyfans_schedules_later_post`

List OnlyFans posts saved for later. Returns the post queue saved for later. The default limit is 10.

- Scope: `onlyfans:read`
- REST: `GET /api/v1/onlyfans/schedules/later/post`
- Params: `channelId` (Required), `limit` (Optional)
### `onlyfans_schedules_later_chat`

List OnlyFans chats saved for later. Returns the chat queue saved for later. The default limit is 10.

- Scope: `onlyfans:read`
- REST: `GET /api/v1/onlyfans/schedules/later/chat`
- Params: `channelId` (Required), `limit` (Optional)
### `onlyfans_posts_get`

Get an OnlyFans post. Returns post fields at the top level. The v1 success flag takes precedence over a provider field of the same name. Other fields, including status and data, belong to the post.

- Scope: `onlyfans:read`
- REST: `GET /api/v1/onlyfans/posts/item`
- Params: `channelId` (Required), `postId` (Required)
### `onlyfans_posts_update`

Update an OnlyFans post. Updates the text, pricing, scheduling or media of an existing OnlyFans post.

- Scope: `onlyfans:write`
- REST: `POST /api/v1/onlyfans/posts/update`
- Params: `channelId` (Required), `id` (Required), `data` (Required), `idempotencyKey` (Optional)
### `onlyfans_posts_delete`

Delete an OnlyFans post. Deletes an existing OnlyFans post by ID.

- Scope: `onlyfans:write`
- REST: `POST /api/v1/onlyfans/posts/delete`
- Params: `channelId` (Required), `id` (Required), `idempotencyKey` (Optional)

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
- REST: `GET /api/v1/onlyfans/conversations/inbox`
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
- Params: `channelId` (Required), `platform` (Required), `messageData` (Required), `chatId` (Required), `recipientId` (Optional), `skipFollowUpCancellation` (Optional), `idempotencyKey` (Optional)
### `onlyfans_conversations_message_stats`

Get OnlyFans message statistics. Returns delivery, view, purchase count/revenue, and reaction statistics for an OnlyFans message by its queue ID.

- Scope: `onlyfans:read`
- REST: `GET /api/v1/onlyfans/conversations/message/stats`
- Params: `channelId` (Required), `queueId` (Required)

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
- Params: `channelId` (Required), `userId` (Required), `listId` (Required), `idempotencyKey` (Optional)
### `onlyfans_lists_members_remove`

Remove a fan from an OnlyFans list. Removes a fan from one of the creator's custom lists.

- Scope: `onlyfans:write`
- REST: `POST /api/v1/onlyfans/lists/members/remove`
- Params: `channelId` (Required), `userId` (Required), `listId` (Required), `idempotencyKey` (Optional)

## Fans

### `onlyfans_fans_update`

Update an OnlyFans fan record. Updates the CRM display name or private notice attached to a fan.

- Scope: `onlyfans:write`
- REST: `POST /api/v1/onlyfans/fans/update`
- Params: `channelId` (Required), `id` (Required), `displayName` (Optional), `notice` (Optional), `idempotencyKey` (Optional)
### `onlyfans_fans_blocked`

List blocked OnlyFans fans. Lists fans who have blocked the creator, with pagination.

- Scope: `onlyfans:read`
- REST: `GET /api/v1/onlyfans/fans/blocked`
- Params: `channelId` (Required), `limit` (Optional), `offset` (Optional)
### `onlyfans_fans_restricted`

List restricted OnlyFans fans. Lists fans restricted by the creator, with pagination.

- Scope: `onlyfans:read`
- REST: `GET /api/v1/onlyfans/fans/restricted`
- Params: `channelId` (Required), `limit` (Optional), `offset` (Optional)
### `onlyfans_fans_block`

List blocked OnlyFans fans. Read-only alias for /fans/blocked. Returns a paginated list without changing fan access.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/fans/block`
- Params: `channelId` (Required), `limit` (Optional), `offset` (Optional)
### `onlyfans_fans_restrict`

List restricted OnlyFans fans. Read-only alias for /fans/restricted. Returns a paginated list without changing fan access.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/fans/restrict`
- Params: `channelId` (Required), `limit` (Optional), `offset` (Optional)

## Subscriptions

### `onlyfans_subscriptions`

List OnlyFans subscribers. Lists subscribers (active, expired or all) with spend, tip, duration and activity filters.

- Scope: `onlyfans:read`
- REST: `POST /api/v1/onlyfans/subscriptions`
- Params: `channelId` (Required), `limit` (Optional), `offset` (Optional), `format` (Optional), `type` (Optional), `more` (Optional), `filter[total_spent]` (Optional), `filter[tips]` (Optional), `filter[duration]` (Optional), `filter[inactive]` (Optional), `filter[signed_up_before]` (Optional), `filter[signed_up_after]` (Optional), `filter[online]` (Optional), `filter[recommenders]` (Optional)
