# Google Business Platform API Reference

Manage Google Business Profile accounts: locations, notifications, analytics, media, posts and reviews.

These tools act on a **connected Google Business channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected Google Business channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`google-business:read` for reads, `google-business:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (11)

## Account

### `google_business_account_me`

Get the authenticated Google Business account. Returns the Google Business Profile account linked to the given channel, including account name and metadata.

- Scope: `google-business:read`
- REST: `GET /api/v1/google-business/account/me`
- Params: `channelId` (Required)

## Locations

### `google_business_locations`

List Google Business locations. Lists the locations of the Google Business account, paginated by page token.

- Scope: `google-business:read`
- REST: `GET /api/v1/google-business/locations`
- Params: `channelId` (Required), `accountName` (Optional), `pageSize` (Optional), `pageToken` (Optional)

## Notifications

### `google_business_notifications_subscribe`

Subscribe to Google Business notifications. Enables Google Business Profile push notifications (e.g. new reviews) for the account.

- Scope: `google-business:write`
- REST: `POST /api/v1/google-business/notifications/subscribe`
- Params: `channelId` (Required), `accountName` (Optional), `idempotencyKey` (Optional)

## Analytics

### `google_business_analytics_location`

Get Google Business location analytics. Returns performance metrics for a single Google Business location over a date range.

- Scope: `google-business:read`
- REST: `POST /api/v1/google-business/analytics/location`
- Params: `channelId` (Required), `locationResourceName` (Required), `startDate` (Required), `endDate` (Required)
### `google_business_analytics_multi`

Get Google Business multi-location analytics. Returns aggregated performance metrics for multiple Google Business locations over a date range.

- Scope: `google-business:read`
- REST: `POST /api/v1/google-business/analytics/multi`
- Params: `channelId` (Required), `locationNames` (Required), `startDate` (Required), `endDate` (Required)

## Media

### `google_business_media_list`

List Google Business media. Lists the media items of a Google Business location, paginated by page size.

- Scope: `google-business:read`
- REST: `GET /api/v1/google-business/media`
- Params: `channelId` (Required), `locationName` (Required), `pageSize` (Optional), `pageToken` (Optional)

## Posts

### `google_business_posts_get`

Get a Google Business post. Retrieves a single Google Business local post by ID.

- Scope: `google-business:read`
- REST: `GET /api/v1/google-business/posts/item`
- Params: `channelId` (Required), `postId` (Required), `locationId` (Required)
### `google_business_posts_delete`

Delete Google Business posts. Deletes one or more Google Business local posts by post and location ID.

- Scope: `google-business:write`
- REST: `POST /api/v1/google-business/posts/delete`
- Params: `channelId` (Required), `posts` (Required), `idempotencyKey` (Optional)

## Comments

### `google_business_posts_comments_create`

Reply to a Google Business review. Creates a reply to a Google Business review by item ID.

- Scope: `google-business:write`
- REST: `POST /api/v1/google-business/posts/comments/create`
- Params: `channelId` (Required), `externalReviewId` (Required), `externalCommentId` (Optional), `messageData` (Required), `idempotencyKey` (Optional)
### `google_business_posts_comments_delete`

Delete a Google Business review reply. Deletes the reply to a Google Business review by item ID.

- Scope: `google-business:write`
- REST: `POST /api/v1/google-business/posts/comments/delete`
- Params: `channelId` (Required), `externalReviewId` (Required), `externalCommentId` (Optional), `idempotencyKey` (Optional)
### `google_business_posts_comments_list`

List Google Business reviews. Lists reviews for a Google Business location, paginated by page token.

- Scope: `google-business:read`
- REST: `GET /api/v1/google-business/posts/comments`
- Params: `channelId` (Required), `locationName` (Optional), `pageSize` (Optional), `pageToken` (Optional)
