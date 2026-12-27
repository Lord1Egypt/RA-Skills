# Threads Platform API Reference

Manage Threads accounts: profile, posts, polls, replies and search.

These tools act on a **connected Threads channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected Threads channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`threads:read` for reads, `threads:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (17)

## Account

### `threads_account_me`

Get the authenticated Threads creator profile. Returns the Threads profile of the authenticated creator for the given channel.

- Scope: `threads:read`
- REST: `GET /api/v1/threads/account/me`
- Params: `channelId` (Required)

## Users

### `threads_users_get`

Look up a Threads profile. Resolves a public Threads profile by username.

- Scope: `threads:read`
- REST: `GET /api/v1/threads/users/item`
- Params: `channelId` (Required), `username` (Required)

## Locations

### `threads_locations_search`

Search Threads location pages. Searches Threads location pages by query or coordinates for location tagging.

- Scope: `threads:read`
- REST: `POST /api/v1/threads/locations/search`
- Params: `channelId` (Required), `query` (Optional), `latitude` (Optional), `longitude` (Optional), `fields` (Optional)

## Posts

### `threads_posts_get`

Get Threads posts. Retrieves one or more Threads posts by ID.

- Scope: `threads:read`
- REST: `GET /api/v1/threads/posts/item`
- Params: `channelId` (Required), `postId` (Required)
### `threads_posts_list`

List Threads posts. Lists the channel's Threads posts with normalized text, media URLs and permalinks.

- Scope: `threads:read`
- REST: `GET /api/v1/threads/posts`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)
### `threads_posts_delete`

Delete Threads posts. Deletes one or more Threads posts by ID.

- Scope: `threads:write`
- REST: `POST /api/v1/threads/posts/delete`
- Params: `channelId` (Required), `postIds` (Required), `idempotencyKey` (Optional)
### `threads_posts_create_poll`

Create a Threads poll. Publishes a poll post with 2–4 options, optionally with a publish delay.

- Scope: `threads:write`
- REST: `POST /api/v1/threads/posts/create/poll`
- Params: `channelId` (Required), `text` (Required), `options` (Required), `publishDelaySec` (Optional), `idempotencyKey` (Optional)
### `threads_posts_poll_get`

Get Threads poll results. Fetches poll results for a Threads post.

- Scope: `threads:read`
- REST: `GET /api/v1/threads/posts/poll/item`
- Params: `channelId` (Required), `threadId` (Required)
### `threads_posts_repost`

Repost a Threads post. Reposts a Threads post to the channel's profile.

- Scope: `threads:write`
- REST: `POST /api/v1/threads/posts/repost`
- Params: `channelId` (Required), `externalPostId` (Required), `idempotencyKey` (Optional)
### `threads_posts_unrepost`

Remove a Threads repost. Removes a repost, identified either by repost ID or by the reposted post's ID.

- Scope: `threads:write`
- REST: `POST /api/v1/threads/posts/unrepost`
- Params: `channelId` (Required), `externalPostId` (Required), `idempotencyKey` (Optional)
### `threads_posts_reposts_list`

List Threads reposts. Lists the channel's reposts.

- Scope: `threads:read`
- REST: `GET /api/v1/threads/posts/reposts`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)
### `threads_posts_quote`

Quote a Threads post. Quotes an existing Threads post with optional text, media or a link attachment.

- Scope: `threads:write`
- REST: `POST /api/v1/threads/posts/quote`
- Params: `channelId` (Required), `quotePostId` (Required), `text` (Optional), `mediaIds` (Optional), `linkAttachment` (Optional), `publishDelaySec` (Optional), `idempotencyKey` (Optional)
### `threads_posts_quotes_list`

List Threads quote posts. Lists the channel's quote posts.

- Scope: `threads:read`
- REST: `GET /api/v1/threads/posts/quotes`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)
### `threads_posts_create_quote`

Create a Threads quote post. Publishes a quote post, optionally with text, media, a link attachment and a publish delay.

- Scope: `threads:write`
- REST: `POST /api/v1/threads/posts/create/quote`
- Params: `channelId` (Required), `quotePostId` (Required), `text` (Optional), `mediaIds` (Optional), `linkAttachment` (Optional), `publishDelaySec` (Optional), `idempotencyKey` (Optional)

## Comments

### `threads_posts_comments_create`

Reply to a Threads post. Creates a reply on a Threads post, optionally attaching media from the workspace.

- Scope: `threads:write`
- REST: `POST /api/v1/threads/posts/comments/create`
- Params: `channelId` (Required), `externalCommentId` (Optional), `externalPostId` (Optional), `messageData` (Required), `idempotencyKey` (Optional)
### `threads_posts_comments_hide`

Hide a Threads reply. Hides or unhides a reply on a Threads post.

- Scope: `threads:write`
- REST: `POST /api/v1/threads/posts/comments/hide`
- Params: `channelId` (Required), `externalCommentId` (Required), `hide` (Required), `idempotencyKey` (Optional)

## Search

### `threads_search`

Search Threads posts. Searches Threads posts by keyword; additional parameters are forwarded to the Threads API.

- Scope: `threads:read`
- REST: `POST /api/v1/threads/search`
- Params: `channelId` (Required), `q` (Required)
