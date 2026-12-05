# RedGifs Platform API Reference

Manage RedGifs creator accounts: profile and posts.

These tools act on a **connected RedGifs channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected RedGifs channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`redgifs:read` for reads, `redgifs:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (12)

## Account

### `redgifs_account_me`

Get the authenticated RedGifs creator profile. Returns the RedGifs profile of the authenticated creator for the given channel, including username, verified status and engagement stats.

- Scope: `redgifs:read`
- REST: `POST /api/v1/redgifs/account/me`
- Params: `channelId` (Required)
### `redgifs_tags`

List RedGifs tags. Fetches the RedGifs tag taxonomy used for content tagging.

- Scope: `redgifs:read`
- REST: `POST /api/v1/redgifs/tags`
- Params: `channelId` (Required)

## Posts

### `redgifs_posts_get`

Get a RedGifs post. Retrieves a single RedGifs post (gif) by ID.

- Scope: `redgifs:read`
- REST: `POST /api/v1/redgifs/posts/get`
- Params: `channelId` (Required), `postId` (Required)
### `redgifs_posts_list`

List RedGifs posts. Lists the channel's RedGifs posts with normalized text, media URLs and likes, paginated by cursor.

- Scope: `redgifs:read`
- REST: `POST /api/v1/redgifs/posts/list`
- Params: `channelId` (Required), `type` (Optional), `order` (Optional), `limit` (Optional), `cursor` (Optional)
### `redgifs_posts_aliases_create`

Create a RedGifs alias link. Creates an alias link for a RedGifs gif so it can be served under an alternative URL.

- Scope: `redgifs:write`
- REST: `POST /api/v1/redgifs/posts/aliases/create`
- Params: `channelId` (Required), `gifId` (Required)
### `redgifs_posts_aliases_list`

List a gif's alias links. Lists the alias links attached to a RedGifs gif.

- Scope: `redgifs:read`
- REST: `POST /api/v1/redgifs/posts/aliases/list`
- Params: `channelId` (Required), `gifId` (Required)
### `redgifs_posts_aliases_get`

Get a RedGifs alias link. Fetches a single alias link by ID.

- Scope: `redgifs:read`
- REST: `POST /api/v1/redgifs/posts/aliases/get`
- Params: `channelId` (Required), `aliasId` (Required)
### `redgifs_posts_aliases_delete`

Delete a RedGifs alias link. Permanently removes an alias link.

- Scope: `redgifs:write`
- REST: `POST /api/v1/redgifs/posts/aliases/delete`
- Params: `channelId` (Required), `aliasId` (Required)
### `redgifs_posts_hide`

Hide a RedGifs gif. Hides a gif from the home and/or trending feeds without unpublishing it.

- Scope: `redgifs:write`
- REST: `POST /api/v1/redgifs/posts/hide`
- Params: `channelId` (Required), `gifId` (Required), `home` (Required), `trending` (Required)
### `redgifs_posts_update`

Update a RedGifs gif. Patches a gif's description, tags, niches, sexuality, publish state and feed visibility.

- Scope: `redgifs:write`
- REST: `POST /api/v1/redgifs/posts/update`
- Params: `channelId` (Required), `gifId` (Required), `description` (Optional), `tags` (Optional), `niches` (Optional), `sexuality` (Optional), `published` (Optional), `hideHome` (Optional), `hideTrending` (Optional)
### `redgifs_posts_delete`

Delete a RedGifs gif. Permanently deletes a RedGifs gif.

- Scope: `redgifs:write`
- REST: `POST /api/v1/redgifs/posts/delete`
- Params: `channelId` (Required), `gifId` (Required)

## Insights

### `redgifs_analytics`

Get RedGifs channel analytics. Fetches the channel's creator analytics, including views and engagement metrics.

- Scope: `redgifs:read`
- REST: `POST /api/v1/redgifs/analytics`
- Params: `channelId` (Required)
