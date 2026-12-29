# RedGifs Platform API Reference

Read RedGifs profiles and manage clips. Analytics and aliases require a verified RedGifs creator account.

These tools act on a **connected RedGifs channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected RedGifs channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`redgifs:read` for reads, `redgifs:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (12)

## Account

### `redgifs_account_me`

Get the authenticated RedGifs creator profile. Returns the RedGifs profile of the authenticated creator for the given channel, including username, verified status and engagement stats.

- Scope: `redgifs:read`
- REST: `GET /api/v1/redgifs/account/me`
- Params: `channelId` (Required)
### `redgifs_tags`

List RedGifs tags. Fetches the RedGifs tag taxonomy used for content tagging.

- Scope: `redgifs:read`
- REST: `GET /api/v1/redgifs/tags`
- Params: `channelId` (Required)

## Posts

### `redgifs_posts_get`

Get a RedGifs post. Retrieves a single RedGifs post (gif) by ID.

- Scope: `redgifs:read`
- REST: `GET /api/v1/redgifs/posts/item`
- Params: `channelId` (Required), `postId` (Required)
### `redgifs_posts_list`

List RedGifs posts. Read clips from data.posts. The default page size is 10. Use new (default) or recent for latest, old or oldest for oldest first, best for views, or trending for trending clips. Pass data.nextCursor as cursor with the same order and limit until data.hasMore is false.

- Scope: `redgifs:read`
- REST: `POST /api/v1/redgifs/posts/list`
- Params: `channelId` (Required), `type` (Optional), `order` (Optional), `limit` (Optional), `cursor` (Optional)
### `redgifs_posts_aliases_create`

Create a RedGifs alias link. Create an alternate URL for a clip. RedGifs requires a verified creator account and returns HTTP 403 with code VerifiedOnly otherwise.

- Scope: `redgifs:write`
- REST: `POST /api/v1/redgifs/posts/aliases/create`
- Params: `channelId` (Required), `gifId` (Required), `idempotencyKey` (Optional)
### `redgifs_posts_aliases_list`

List a gif's alias links. Requires a verified RedGifs creator. Pass the clip ID as gifId. A missing or inaccessible alias list may return HTTP 404.

- Scope: `redgifs:read`
- REST: `GET /api/v1/redgifs/posts/aliases`
- Params: `channelId` (Required), `gifId` (Required)
### `redgifs_posts_aliases_get`

Get a RedGifs alias link. Requires a verified RedGifs creator. Pass the alias record’s id as aliasId. A missing alias returns HTTP 404.

- Scope: `redgifs:read`
- REST: `GET /api/v1/redgifs/posts/aliases/item`
- Params: `channelId` (Required), `aliasId` (Required)
### `redgifs_posts_aliases_delete`

Delete a RedGifs alias link. Remove an alias and keep the original clip. Pass the alias ID as aliasId. Requires a verified creator account on RedGifs.

- Scope: `redgifs:write`
- REST: `POST /api/v1/redgifs/posts/aliases/delete`
- Params: `channelId` (Required), `aliasId` (Required), `idempotencyKey` (Optional)
### `redgifs_posts_hide`

Hide a RedGifs gif. Hides a gif from the home and/or trending feeds without unpublishing it.

- Scope: `redgifs:write`
- REST: `POST /api/v1/redgifs/posts/hide`
- Params: `channelId` (Required), `gifId` (Required), `home` (Required), `trending` (Required), `idempotencyKey` (Optional)
### `redgifs_posts_update`

Update a RedGifs gif. Patches a gif's description, tags, niches, sexuality, publish state and feed visibility.

- Scope: `redgifs:write`
- REST: `POST /api/v1/redgifs/posts/update`
- Params: `channelId` (Required), `gifId` (Required), `description` (Optional), `tags` (Optional), `niches` (Optional), `sexuality` (Optional), `published` (Optional), `hideHome` (Optional), `hideTrending` (Optional), `idempotencyKey` (Optional)
### `redgifs_posts_delete`

Delete a RedGifs gif. Permanently deletes a RedGifs gif.

- Scope: `redgifs:write`
- REST: `POST /api/v1/redgifs/posts/delete`
- Params: `channelId` (Required), `gifId` (Required), `idempotencyKey` (Optional)

## Insights

### `redgifs_analytics`

Get RedGifs channel analytics. Read views and engagement for a verified RedGifs creator. Unverified creators receive HTTP 403 with code VerifiedOnly.

- Scope: `redgifs:read`
- REST: `GET /api/v1/redgifs/analytics`
- Params: `channelId` (Required)
