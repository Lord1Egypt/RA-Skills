# Pinterest Platform API Reference

Manage Pinterest accounts: profile, pins, boards, media and analytics.

These tools act on a **connected Pinterest channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected Pinterest channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`pinterest:read` for reads, `pinterest:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (22)

## Account

### `pinterest_account_me`

Get the authenticated Pinterest account

- Scope: `pinterest:read`
- REST: `GET /api/v1/pinterest/account/me`
- Params: `channelId` (Required)

## Boards

### `pinterest_boards_list`

List Pinterest boards

- Scope: `pinterest:read`
- REST: `GET /api/v1/pinterest/boards`
- Params: `channelId` (Required), `ad_account_id` (Optional), `bookmark` (Optional), `page_size` (Optional)
### `pinterest_boards_get`

Get a Pinterest board

- Scope: `pinterest:read`
- REST: `GET /api/v1/pinterest/boards/item`
- Params: `channelId` (Required), `board_id` (Required)
### `pinterest_boards_create`

Create a Pinterest board

- Scope: `pinterest:write`
- REST: `POST /api/v1/pinterest/boards/create`
- Params: `channelId` (Required), `name` (Required), `description` (Optional), `privacy` (Optional), `is_ads_only` (Optional), `idempotencyKey` (Optional)
### `pinterest_boards_sections`

List Pinterest board sections

- Scope: `pinterest:read`
- REST: `GET /api/v1/pinterest/boards/sections`
- Params: `channelId` (Required), `board_id` (Required), `ad_account_id` (Optional), `bookmark` (Optional), `page_size` (Optional)
### `pinterest_boards_update`

Update a Pinterest board

- Scope: `pinterest:write`
- REST: `POST /api/v1/pinterest/boards/update`
- Params: `channelId` (Required), `board_id` (Required), `ad_account_id` (Optional), `bookmark` (Optional), `page_size` (Optional), `name` (Optional), `description` (Optional), `privacy` (Optional), `idempotencyKey` (Optional)
### `pinterest_boards_delete`

Delete a Pinterest board

- Scope: `pinterest:write`
- REST: `POST /api/v1/pinterest/boards/delete`
- Params: `channelId` (Required), `board_id` (Required), `ad_account_id` (Optional), `bookmark` (Optional), `page_size` (Optional), `idempotencyKey` (Optional)
### `pinterest_boards_pins`

List pins on a Pinterest board

- Scope: `pinterest:read`
- REST: `POST /api/v1/pinterest/boards/pins`
- Params: `channelId` (Required), `board_id` (Required), `pin_filter` (Optional), `ad_account_id` (Optional), `bookmark` (Optional), `page_size` (Optional)
### `pinterest_boards_sections_create`

Create a Pinterest board section

- Scope: `pinterest:write`
- REST: `POST /api/v1/pinterest/boards/sections/create`
- Params: `channelId` (Required), `board_id` (Required), `name` (Required), `ad_account_id` (Optional), `idempotencyKey` (Optional)
### `pinterest_boards_sections_update`

Update a Pinterest board section

- Scope: `pinterest:write`
- REST: `POST /api/v1/pinterest/boards/sections/update`
- Params: `channelId` (Required), `board_id` (Required), `section_id` (Required), `name` (Required), `ad_account_id` (Optional), `idempotencyKey` (Optional)
### `pinterest_boards_sections_delete`

Delete a Pinterest board section

- Scope: `pinterest:write`
- REST: `POST /api/v1/pinterest/boards/sections/delete`
- Params: `channelId` (Required), `board_id` (Required), `section_id` (Required), `ad_account_id` (Optional), `idempotencyKey` (Optional)
### `pinterest_boards_sections_pins`

List pins on a Pinterest board section

- Scope: `pinterest:read`
- REST: `GET /api/v1/pinterest/boards/sections/pins`
- Params: `channelId` (Required), `board_id` (Required), `section_id` (Required), `ad_account_id` (Optional), `bookmark` (Optional), `page_size` (Optional)

## Posts

### `pinterest_posts_list`

List Pinterest pins

- Scope: `pinterest:read`
- REST: `GET /api/v1/pinterest/posts`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)
### `pinterest_posts_get`

Get a Pinterest pin

- Scope: `pinterest:read`
- REST: `GET /api/v1/pinterest/posts/item`
- Params: `channelId` (Required), `pinId` (Required), `adAccountId` (Optional)
### `pinterest_posts_delete`

Delete a Pinterest pin

- Scope: `pinterest:write`
- REST: `POST /api/v1/pinterest/posts/delete`
- Params: `channelId` (Required), `params` (Required), `idempotencyKey` (Optional)
### `pinterest_posts_update`

Update a Pinterest pin

- Scope: `pinterest:write`
- REST: `POST /api/v1/pinterest/posts/update`
- Params: `channelId` (Required), `pinId` (Required), `adAccountId` (Optional), `params` (Required), `idempotencyKey` (Optional)
### `pinterest_posts_save`

Save a Pinterest pin to a board

- Scope: `pinterest:write`
- REST: `POST /api/v1/pinterest/posts/save`
- Params: `channelId` (Required), `pinId` (Required), `adAccountId` (Optional), `params` (Required), `idempotencyKey` (Optional)
### `pinterest_posts_pins`

List the Pinterest account's pins

- Scope: `pinterest:read`
- REST: `POST /api/v1/pinterest/posts/pins`
- Params: `channelId` (Required), `pin_filter` (Optional), `pin_metrics` (Optional), `include_protected_pins` (Optional), `pin_type` (Optional), `creative_types` (Optional), `ad_account_id` (Optional), `bookmark` (Optional), `page_size` (Optional)

## Analytics

### `pinterest_analytics_pins`

Get Pinterest analytics for multiple pins

- Scope: `pinterest:read`
- REST: `POST /api/v1/pinterest/analytics/pins`
- Params: `channelId` (Required), `pin_ids` (Required), `start_date` (Required), `end_date` (Required), `app_types` (Optional), `metric_types` (Required), `ad_account_id` (Optional)

## Media

### `pinterest_media_list`

List Pinterest media uploads

- Scope: `pinterest:read`
- REST: `GET /api/v1/pinterest/media`
- Params: `channelId` (Required), `ad_account_id` (Optional), `bookmark` (Optional), `page_size` (Optional)
### `pinterest_media_register`

Register a Pinterest media upload

- Scope: `pinterest:write`
- REST: `POST /api/v1/pinterest/media/register`
- Params: `channelId` (Required), `params` (Required), `idempotencyKey` (Optional)
### `pinterest_media_get`

Get Pinterest media upload status

- Scope: `pinterest:read`
- REST: `POST /api/v1/pinterest/media/get`
- Params: `channelId` (Required), `params` (Required)
