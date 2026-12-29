# Snapchat Platform API Reference

Manage Snapchat accounts: profile, posts, stories, Spotlight, analytics and sharing policies.

These tools act on a **connected Snapchat channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected Snapchat channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`snapchat:read` for reads, `snapchat:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (14)

## Account

### `snapchat_account_me`

Get the authenticated Snapchat profile. Returns the Snapchat public profile of the authenticated user for the given channel, including display name and profile metadata.

- Scope: `snapchat:read`
- REST: `GET /api/v1/snapchat/account/me`
- Params: `channelId` (Required)
### `snapchat_users_get`

Get a Snapchat user profile. Retrieves a Snapchat public profile by upstream profile ID for the given channel.

- Scope: `snapchat:read`
- REST: `GET /api/v1/snapchat/users/item`
- Params: `channelId` (Required), `profileId` (Optional)
### `snapchat_organizations_profiles`

List organization public profiles. Lists the public profiles of a Snapchat organization, paginated by cursor.

- Scope: `snapchat:read`
- REST: `GET /api/v1/snapchat/organizations/profiles`
- Params: `channelId` (Required), `organizationId` (Optional), `limit` (Optional), `cursor` (Optional)
### `snapchat_users_discover`

Discover Snapchat users. Returns Snapchat users surfaced by the Discover feed for the given channel.

- Scope: `snapchat:read`
- REST: `GET /api/v1/snapchat/users/discover`
- Params: `channelId` (Required)
### `snapchat_search`

Search Snapchat users. Searches Snapchat public profiles by name.

- Scope: `snapchat:read`
- REST: `POST /api/v1/snapchat/search`
- Params: `channelId` (Required), `query` (Required)

## Posts

### `snapchat_posts_get`

Get Snapchat posts. Look up 1–20 Snapchat posts. Bare IDs select Spotlights. You can also prefix an ID with spotlight:, story: or saved_story:. Check partial and each post’s code and skipped fields before using the available media and stats.

- Scope: `snapchat:read`
- REST: `GET /api/v1/snapchat/posts/item`
- Params: `channelId` (Required), `postId` (Required)
### `snapchat_posts_overview`

Get a Snapchat post overview. Returns an overview of the channel's Snapchat posts with aggregated metrics.

- Scope: `snapchat:read`
- REST: `GET /api/v1/snapchat/posts/overview`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)

## Stories

### `snapchat_posts_stories`

List Snapchat stories. Lists the channel's public Snapchat stories, paginated by cursor.

- Scope: `snapchat:read`
- REST: `GET /api/v1/snapchat/posts/stories`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)
### `snapchat_posts_stories_snaps`

List snaps in a Snapchat story. Lists the individual snaps of a public Snapchat story, paginated by cursor.

- Scope: `snapchat:read`
- REST: `GET /api/v1/snapchat/posts/stories/snaps`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional), `storyId` (Required)
### `snapchat_posts_stories_saved`

List saved Snapchat stories. Lists the channel's saved Snapchat stories, filterable by visibility, paginated by cursor.

- Scope: `snapchat:read`
- REST: `GET /api/v1/snapchat/posts/stories/saved`
- Params: `channelId` (Required), `visibility` (Optional), `limit` (Optional), `cursor` (Optional)
### `snapchat_posts_stories_saved_snaps`

List snaps in a saved Snapchat story. Lists the individual snaps of a saved Snapchat story, paginated by cursor.

- Scope: `snapchat:read`
- REST: `GET /api/v1/snapchat/posts/stories/saved/snaps`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional), `savedStoryId` (Required)

## Spotlight

### `snapchat_posts_spotlight_list`

List Snapchat Spotlight posts. Lists the channel's Snapchat Spotlight posts, paginated by cursor.

- Scope: `snapchat:read`
- REST: `GET /api/v1/snapchat/posts/spotlight`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)
### `snapchat_posts_spotlight_get`

Get a Snapchat Spotlight post. Retrieves a single Snapchat Spotlight post by ID.

- Scope: `snapchat:read`
- REST: `GET /api/v1/snapchat/posts/spotlight/item`
- Params: `channelId` (Required), `spotlightId` (Required)

## Analytics

### `snapchat_analytics_stats`

Get Snapchat analytics stats. Returns engagement stats for a Snapchat profile, story, saved story or Spotlight post.

- Scope: `snapchat:read`
- REST: `POST /api/v1/snapchat/analytics/stats`
- Params: `channelId` (Required), `type` (Required), `id` (Optional), `limit` (Optional), `cursor` (Optional)
