# LinkedIn Platform API Reference

Manage LinkedIn accounts: profile, posts, comments, organizations and media.

These tools act on a **connected LinkedIn channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected LinkedIn channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`linkedin:read` for reads, `linkedin:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (19)

## Account

### `linkedin_account_me`

Get the authenticated LinkedIn member profile

- Scope: `linkedin:read`
- REST: `GET /api/v1/linkedin/account/me`
- Params: `id` (Required)
### `linkedin_account_overview`

Get a LinkedIn profile page overview

- Scope: `linkedin:read`
- REST: `GET /api/v1/linkedin/account/overview`
- Params: `channelId` (Required), `identifier` (Optional)

## Posts

### `linkedin_posts_get`

Get LinkedIn posts

- Scope: `linkedin:read`
- REST: `GET /api/v1/linkedin/posts/item`
- Params: `channelId` (Required), `postId` (Required), `enrichMedia` (Optional)
### `linkedin_posts_list`

List LinkedIn posts

- Scope: `linkedin:read`
- REST: `GET /api/v1/linkedin/posts`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)
### `linkedin_posts_delete`

Delete LinkedIn posts

- Scope: `linkedin:write`
- REST: `POST /api/v1/linkedin/posts/delete`
- Params: `channelId` (Required), `postIds` (Required), `idempotencyKey` (Optional)
### `linkedin_posts_update`

Update a LinkedIn post

- Scope: `linkedin:write`
- REST: `POST /api/v1/linkedin/posts/update`
- Params: `channelId` (Required), `postUrn` (Required), `commentary` (Optional), `contentCallToActionLabel` (Optional), `contentLandingPage` (Optional), `idempotencyKey` (Optional)
### `linkedin_posts_reshare`

Reshare a LinkedIn post

- Scope: `linkedin:write`
- REST: `POST /api/v1/linkedin/posts/reshare`
- Params: `channelId` (Required), `authorUrn` (Optional), `parentPostUrn` (Required), `commentary` (Optional), `idempotencyKey` (Optional)
### `linkedin_posts_overview`

Get LinkedIn post overview metrics

- Scope: `linkedin:read`
- REST: `POST /api/v1/linkedin/posts/overview`
- Params: `channelId` (Required), `postUrn` (Required), `urn` (Optional), `preferLifetime` (Optional)

## Comments

### `linkedin_posts_comments_create`

Create a LinkedIn comment

- Scope: `linkedin:write`
- REST: `POST /api/v1/linkedin/posts/comments/create`
- Params: `channelId` (Required), `externalPostId` (Required), `externalCommentId` (Optional), `messageData` (Required), `idempotencyKey` (Optional)
### `linkedin_posts_comments_delete`

Delete a LinkedIn comment

- Scope: `linkedin:write`
- REST: `POST /api/v1/linkedin/posts/comments/delete`
- Params: `channelId` (Required), `externalCommentId` (Required), `externalPostId` (Required), `idempotencyKey` (Optional)
### `linkedin_posts_comments_get`

List LinkedIn post comments

- Scope: `linkedin:read`
- REST: `GET /api/v1/linkedin/posts/comments/item`
- Params: `channelId` (Required), `targetUrn` (Required), `commentId` (Optional), `start` (Optional), `count` (Optional)
### `linkedin_posts_comments_replies`

List LinkedIn comment replies

- Scope: `linkedin:read`
- REST: `GET /api/v1/linkedin/posts/comments/replies`
- Params: `channelId` (Required), `commentUrn` (Required), `start` (Optional), `count` (Optional)
### `linkedin_posts_comments_update`

Update a LinkedIn comment

- Scope: `linkedin:write`
- REST: `POST /api/v1/linkedin/posts/comments/update`
- Params: `channelId` (Required), `targetUrn` (Required), `commentId` (Required), `text` (Required), `actor` (Optional), `idempotencyKey` (Optional)

## Media

### `linkedin_media_get`

Get LinkedIn media by URN

- Scope: `linkedin:read`
- REST: `POST /api/v1/linkedin/media/get`
- Params: `channelId` (Required), `type` (Required), `ids` (Required)

## Organizations

### `linkedin_organizations_get`

Get LinkedIn organizations by URN

- Scope: `linkedin:read`
- REST: `POST /api/v1/linkedin/organizations/get`
- Params: `channelId` (Required), `organizationIds` (Required)
### `linkedin_organizations_find`

Find a LinkedIn organization by vanity name

- Scope: `linkedin:read`
- REST: `GET /api/v1/linkedin/organizations/find`
- Params: `channelId` (Required), `vanityName` (Required)
### `linkedin_organizations_find_parent`

Find a LinkedIn organization by parent URN

- Scope: `linkedin:read`
- REST: `GET /api/v1/linkedin/organizations/find/parent`
- Params: `channelId` (Required), `parentUrn` (Required)
### `linkedin_organizations_followers_count`

Get LinkedIn organization follower counts

- Scope: `linkedin:read`
- REST: `GET /api/v1/linkedin/organizations/followers/count`
- Params: `channelId` (Required), `organizationUrn` (Required)
### `linkedin_organizations_role_request`

Request a LinkedIn organization role

- Scope: `linkedin:write`
- REST: `POST /api/v1/linkedin/organizations/role/request`
- Params: `channelId` (Required), `role` (Required), `state` (Required), `organization` (Required), `roleAssignee` (Required), `idempotencyKey` (Optional)
