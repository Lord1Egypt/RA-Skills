# Reddit Platform API Reference

Manage Reddit accounts: profile, posts, comments, votes and subreddit discovery.

These tools act on a **connected Reddit channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected Reddit channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`reddit:read` for reads, `reddit:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (19)

## Account

### `reddit_account_me`

Get the authenticated Reddit creator profile

- Scope: `reddit:read`
- REST: `GET /api/v1/reddit/account/me`
- Params: `channelId` (Required)
### `reddit_users_profile`

Look up a Reddit user profile

- Scope: `reddit:read`
- REST: `GET /api/v1/reddit/users/profile`
- Params: `channelId` (Required), `username` (Required)
### `reddit_subreddits_search_by_name`

Search subreddits by name

- Scope: `reddit:read`
- REST: `POST /api/v1/reddit/subreddits/search-by-name`
- Params: `query` (Required), `include_nsfw` (Optional), `exact` (Optional), `channelId` (Optional)
### `reddit_subreddits_search`

Search subreddits by relevance

- Scope: `reddit:read`
- REST: `POST /api/v1/reddit/subreddits/search`
- Params: `query` (Required), `limit` (Optional), `channelId` (Optional)
### `reddit_subreddits_flairs`

List a subreddit's post flair templates. Fetches the user-selectable post flairs of a subreddit and whether the subreddit requires a flair to post.

- Scope: `reddit:read`
- REST: `GET /api/v1/reddit/subreddits/flairs`
- Params: `subreddit` (Required), `channelId` (Optional)
### `reddit_subreddits_wiki`

List a subreddit's wiki pages. Fetches the wiki pages of a subreddit. Revision metadata is only returned when fetching a single page.

- Scope: `reddit:read`
- REST: `GET /api/v1/reddit/subreddits/wiki`
- Params: `subreddit` (Required), `channelId` (Optional)
### `reddit_subreddits_wiki_page`

Get a subreddit's wiki page. Fetches a single wiki page of a subreddit, including its Markdown content and revision metadata.

- Scope: `reddit:read`
- REST: `GET /api/v1/reddit/subreddits/wiki/page`
- Params: `subreddit` (Required), `pageName` (Required), `channelId` (Optional)
### `reddit_info`

Fetches item(s) by fullnames, url, or subreddits

- Scope: `reddit:read`
- REST: `POST /api/v1/reddit/info`
- Params: `channelId` (Optional), `fullnames` (Optional), `url` (Optional), `subreddits` (Optional)

## Posts

### `reddit_posts_get`

Get a Reddit post

- Scope: `reddit:read`
- REST: `GET /api/v1/reddit/posts/item`
- Params: `channelId` (Required), `postId` (Required)
### `reddit_posts_list`

List Reddit posts

- Scope: `reddit:read`
- REST: `GET /api/v1/reddit/posts`
- Params: `channelId` (Required), `limit` (Optional), `cursor` (Optional)
### `reddit_posts_delete`

Delete Reddit posts

- Scope: `reddit:write`
- REST: `POST /api/v1/reddit/posts/delete`
- Params: `channelId` (Required), `postIds` (Required), `idempotencyKey` (Optional)
### `reddit_posts_sticky`

Sticky a Reddit post

- Scope: `reddit:write`
- REST: `POST /api/v1/reddit/posts/sticky`
- Params: `channelId` (Required), `postId` (Required), `isSticky` (Required), `slot` (Optional), `idempotencyKey` (Optional)
### `reddit_posts_update`

Update a Reddit post

- Scope: `reddit:write`
- REST: `POST /api/v1/reddit/posts/update`
- Params: `channelId` (Required), `postId` (Required), `text` (Required), `idempotencyKey` (Optional)
### `reddit_posts_vote`

Vote on a Reddit post

- Scope: `reddit:write`
- REST: `POST /api/v1/reddit/posts/vote`
- Params: `channelId` (Required), `postId` (Required), `type` (Required), `idempotencyKey` (Optional)

## Comments

### `reddit_posts_comments_create`

Create a Reddit comment

- Scope: `reddit:write`
- REST: `POST /api/v1/reddit/posts/comments/create`
- Params: `channelId` (Required), `externalCommentId` (Optional), `externalPostId` (Optional), `messageData` (Required), `idempotencyKey` (Optional)
### `reddit_posts_comments_delete`

Delete a Reddit comment

- Scope: `reddit:write`
- REST: `POST /api/v1/reddit/posts/comments/delete`
- Params: `channelId` (Required), `commentId` (Required), `idempotencyKey` (Optional)
### `reddit_posts_comments_update`

Update a Reddit comment

- Scope: `reddit:write`
- REST: `POST /api/v1/reddit/posts/comments/update`
- Params: `channelId` (Required), `commentId` (Required), `text` (Optional), `idempotencyKey` (Optional)
### `reddit_posts_comments_vote`

Vote on a Reddit comment

- Scope: `reddit:write`
- REST: `POST /api/v1/reddit/posts/comments/vote`
- Params: `channelId` (Required), `commentId` (Required), `direction` (Required), `idempotencyKey` (Optional)
### `reddit_posts_comments_reply`

Reply to a Reddit comment

- Scope: `reddit:write`
- REST: `POST /api/v1/reddit/posts/comments/reply`
- Params: `channelId` (Required), `commentId` (Required), `text` (Required), `idempotencyKey` (Optional)
