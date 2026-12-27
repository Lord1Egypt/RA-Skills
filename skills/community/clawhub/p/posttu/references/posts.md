# Posts, Channels, Media & Publishing Reference

This guide covers all 14 workspace publishing tools for channels, upload verification and status, posts, drafts, approval pool actions, bulk uploads, and Fansly permission payloads via **MCP Tools** and **HTTP REST API Endpoints**.

## Verify publication before sending again

Confirm the intended channels, timing and any paid action first. Send a stable `idempotencyKey` with MCP `create_post`, `send_message` or `bulk_upload_posts`. For REST, send the `Idempotency-Key` header with `POST /api/v1/posts/create`, `POST /api/v1/inbox/send-message` or `POST /api/v1/posts/bulk`. Keep the same key and payload across transport retries. These three MCP tools default to the same receipt for identical inputs for 24 hours. MCP `send_comment` and all connected platform writes accept an optional `idempotencyKey` with no default. In REST, supply `Idempotency-Key` on `POST /api/v1/inbox/send-comment` or the platform write route. Reads do not need a key. Use a new key only for a separately authorized send. Set `postDetails.base.publishDeadline` to an ISO timestamp after the first attempt when timing matters.

Save every receipt ID. Acceptance confirms the request only. With `posts:read`, call `get_post` and match the ID in `data.posts`, or use `list_posts` with `ids` for up to 100 IDs. Inspect each destination and reply. Only `publishing.phase = published` confirms publication. Report the safe reason, `nextAttemptAt` and `nextAction`. A retry can have legacy `postStatus = SCHEDULED`. Use `phase = delayed` to find retries and delays. For changes, use `updatedSince` with the returned cursor. Bound polling with `checkAfter` and a deadline. Never promise a follow-up unless it can run.

For uncertain sends, check `get_message_history`. For a bulk receipt, pass `bulkUploadGroupId` to `get_bulk_upload_status` as `groupId`. On HTTP 429, respect `retryAfterSeconds`.

On partial dispatch, a timeout or `action = reconcile`, keep the existing IDs and check each destination before any other write. Never repeat the batch. If access is missing, ask the user to check the dashboard. To stop retries after confirmation, call `move_post_to_draft` with one `postId`, `isMultiPost: false` and the latest `publishing.revision` as `expectedRevision`. Refetch on conflict. See [Publishing status](https://docs.posttu.com/guides/publishing-status).

## Core Operations

### 1. Listing Connected Channels
Discover connected social media channel IDs, platforms, usernames, and connection status before creating posts.
- **MCP Tool**: `list_channels` (Scope: `channels:read`)
- **REST Endpoint**: `GET /api/v1/channels/list`
- **Query Parameters**:
  - `onlySocialChannels` (boolean, optional, default `false`): Return only social media publishing channels.

### 2. Uploading & Finalizing Media
Media assets are uploaded separately and referenced by ID in `base.media` (or channel override `media`). Keep upload status separate from post status.
1. **Request presigned URL (REST)**: `POST /api/media/upload` with `{ filename, contentType, extension, sessionId, bytes, meta? }` → returns `{ url, method: "PUT", mediaId }`.
2. **Upload bytes (REST)**: `PUT` raw file bytes to the presigned `url`.
3. **Finalize uploaded media**:
   - **MCP Tool**: `finalize_media` (Scope: `posts:write`)
   - **REST Endpoint**: `POST /api/v1/media/finalize`
   - **Body Parameters**: `mediaIds` (array of up to 50 strings, required).
4. Attach only IDs verified with `exists: true` and status `PROCESSING` or `LIVE`. Check each asset via `get_media_status` with `{"id":"media_abc123"}` or `GET /api/media/{id}/status` (`posts:read`). Check the PUT on `PENDING`, recheck `PROCESSING` with bounded backoff, and stop on `FAILED` or a missing ID.
5. Verify the resulting post IDs with `get_post`. A `LIVE` file alone does not confirm the post was scheduled or published.
*(For remote public URLs, `bulk_upload_posts` supports `mediaUrl` transloading without manual upload.)*

### 3. Listing Posts
Retrieve social media posts, drafts, and approval pool items.
- **MCP Tool**: `list_posts` (Scope: `posts:read`)
- **REST Endpoint**: `POST /api/v1/posts`
- **Body Parameters**:
  - `from` (string, optional): ISO-8601 start date boundary.
  - `to` (string, optional): ISO-8601 end date boundary.
  - `limit` (number, optional): Page size limit.
  - `cursor` (string, optional) is an opaque continuation token.
  - `ids` accepts 1–100 post IDs. Match results by ID even when ordered differently.
  - `phase` filters delivery, including `retry_scheduled`, `verifying`, `failed`, `queued`, `awaiting_approval`, `handed_off` and `published`.
  - `updatedSince` accepts an ISO timestamp and orders by update time and ID.

### 4. Getting a Single Post
Retrieve details of a specific post by ID (schedule status, target channels, published metadata).
- **MCP Tool**: `get_post` (Scope: `posts:read`)
- **REST Endpoint**: `GET /api/v1/posts/{id}`
- **Path Parameters**:
  - `id` (string, required): Post ID.

### 5. Creating & Scheduling Posts
Create one or more posts, drafts, or approval pool submissions across targeted channels with shared base settings and per-channel overrides.
- **MCP Tool**: `create_post` (Scope: `posts:write`)
- **REST Endpoint**: `POST /api/v1/posts/create`
- **Body Parameters**:
  - `postDetails` (object, required):
    - `base` (object, required): Shared configuration (`publishDeadline`, `text`, `title`, `firstComment`, `media`, `timestamp`, `shouldPostImmediately`, `useNextSlot`, `isNsfw`, `postType`, `assignedApprovers`, `requireAllApprovers`, `generateShortLink`, `thread`, `poll`, `other`).
    - `channels` (array of channel IDs OR object map of channel ID → per-channel override `{ text?, title?, firstComment?, media?, timestamp?, postType?, poll?, other? }`, required).
  - `isDraft` (boolean, optional, default `false`): Save as drafts instead of scheduling.
  - `autoShiftOnLimit` (boolean, optional, default `false`): Automatically shift to the next available slot if the daily limit is reached.

#### Threads & Automatic Numbering
For thread-capable platforms (**X** 280 chars, **Bluesky** 300 chars, **Threads** 500 chars, **Mastodon** 500 chars), pass follow-up posts in `base.thread` as `[{ text?, media? }]`. To auto-number thread posts, pass `other.threadCounter: { enabled: true, format: "1/N" | "(1/N)" | "[1/N]" | "1/" | "🧵 1/" | "custom" | "none", placement: "bottom" | "top" | "inline", customTemplate? }`.

#### Platform-Specific Settings (`other`)
Key platform settings by uppercase platform name inside `base.other` or channel override `other`:
- **TWITTER**: `{ replySettings?: "everyone" | "peopleYouFollow" | "onlyYourSubscribers" | "onlyPeopleYouMention", audienceSettings?: "public" | "subscribers" }`
- **REDDIT**: `{ subreddit: string (required), subredditType?, spoiler?, over18?, pinned?, postWithRedgifsLink?, redgifsChannelId?, redgifsLink? }`
- **TIKTOK**: `{ allowComments?, allowDuet?, allowStitch?, isDirectPost?, isAigc?, brandOrganicToggle?, brandContentToggle?, coverTimestampMs?, audienceSettings?: "PUBLIC_TO_EVERYONE" | "MUTUAL_FOLLOW_FRIENDS" | "FOLLOWER_OF_CREATOR" | "SELF_ONLY" }`
- **YOUTUBE**: `{ visibility?: "public" | "unlisted" | "private", category?, madeForKids?, notifySubscribers?, tags?: string[], containsSyntheticMedia? }`
- **INSTAGRAM**: `{ shareToFeed?, locationId?, coverTimestampMs?, userTags?: Array<{ username, x, y }> }`
- **LINKEDIN**: `{ visibility?: "PUBLIC" | "CONNECTIONS" }`
- **PINTEREST**: `{ boardId: string (required), boardSectionId?, linkTo?, altText?, aiDisclosures?: Array<"AI_MODIFIED" | "SYNTHETIC_PERFORMER"> }`
- **THREADS**: `{ reply_control?: "everyone" | "accounts_you_follow" | "mentioned_only", topic_tag?, is_spoiler_media?, enable_reply_approvals?, crossreshare_to_ig? }`
- **MASTODON**: `{ visibility?: "public" | "unlisted" | "private" | "direct", sensitive?, spoilerText?, language? }`
- **BLUESKY**: `{ langs?: string[], labels?: string[], replySettings?: object[] }`
- **REDGIFS**: `{ tags: string[] (required), private?, keepAudio? }`
- **FANSLY**: `{ price?, subscriptionTier?, postToFyp?, postToWalls?, pinToWalls?, expiration?, permissions?, replyPermissions?, pollPermissions?, lockedText? }`
- **ONLYFANS**: `{ price?, expiration? }`

### 6. Updating a Post
Update content, title, first comment, media, schedule timestamp, poll, thread, or platform settings of an existing post.
- **MCP Tool**: `update_post` (Scope: `posts:write`)
- **REST Endpoint**: `POST /api/v1/posts/update`
- **Body Parameters**:
  - `id` (string, required): Post ID.
  - `text`, `title`, `firstComment`, `media`, `timestamp`, `isNsfw`, `postType`, `poll`, `other`, `thread` (all optional).

### 7. Deleting a Post
Delete a scheduled post, draft, or published post entry by ID.
- **MCP Tool**: `delete_post` (Scope: `posts:delete`)
- **REST Endpoint**: `DELETE /api/v1/posts/{id}`
- **Parameters**:
  - `id` (string, required path parameter): Post ID to delete.
  - `isScheduled` (boolean, optional query parameter, default `true`): Whether the post is currently scheduled.

### 8. Bulk Uploading Posts
Create and schedule batches of posts via JSON array payload.
- **MCP Tool**: `bulk_upload_posts` (Scope: `posts:write`)
- **REST Endpoint**: `POST /api/v1/posts/bulk`
- **Body Parameters**:
  - `isDraft` (boolean, optional, default `false`): Save posts as drafts.
  - `posts` (array, required): Array of post objects (`platform`, `channelId`, `timestamp` required; optional `text`, `title`, `mediaUrl`, `mediaId`, `postImmediately`, `other`).

### 9. Checking Bulk Upload Status
Retrieve processing status and progress logs for a bulk upload operation.
- **MCP Tool**: `get_bulk_upload_status` (Scope: `posts:read`)
- **REST Endpoint**: `GET /api/v1/posts/bulk/status`
- **Query Parameters**:
  - `groupId` (string, required): Bulk upload group ID returned from `bulk_upload_posts`.

### 10. Approving & Rejecting Posts
- **Approve Posts**:
  - **MCP Tool**: `approve_posts` (Scope: `posts:write`)
  - **REST Endpoint**: `POST /api/v1/posts/approve`
  - **Body Parameters**: `postIds` (array of strings, required), `scheduleMode` (`"SCHEDULE_APPROVED"` | `"WAIT_FOR_ALL"`, optional).
- **Reject Posts**:
  - **MCP Tool**: `reject_posts` (Scope: `posts:write`)
  - **REST Endpoint**: `POST /api/v1/posts/reject`
  - **Body Parameters**: `postIds` (array of strings, required), `reason` (string, optional).

### 11. Reverting a Post to Draft
Move a scheduled or approved post back to draft status.
- **MCP Tool**: `move_post_to_draft` (Scope: `posts:write`)
- **REST Endpoint**: `PATCH /api/v1/posts/draft`
- **Body Parameters**:
  - `postId` (string, required): Post ID to revert.
  - `isMultiPost` (boolean, optional, default `false`): Revert entire multi-post group. Keep false for targeted recovery.
  - `expectedRevision` is the latest per-post revision for a single-target change.

### 12. Generating Fansly Permissions Payload
Generate the Fansly permissions payload for post paywalls, subscription tier gates, follow gates, or tip thresholds.
- **MCP Tool**: `generate_fansly_permissions` (Scope: `fansly:write`)
- **REST Endpoint**: `POST /api/v1/fansly/account/permissions`
- **Body Parameters**: `isFree` (boolean), `price` (number), `requireSubscription` (boolean), `subscriptionTierId` (string), `requireTipped` (boolean), `tipAmount` (number), `requireFollowing` (boolean), `requireFollowedByMe` (boolean), `requireMediaPurchases` (boolean), `mediaPurchasesAmount` (number), `validBefore` (string).

---

## Execution Templates

### Example 1: Cross-Post with Per-Channel TikTok Settings
```json
{
  "name": "create_post",
  "arguments": {
    "postDetails": {
      "base": {
        "text": "New UI release!",
        "timestamp": "2026-07-05T12:00:00Z",
        "shouldPostImmediately": false
      },
      "channels": {
        "ch_tw1": {},
        "ch_tk1": {
          "other": {
            "TIKTOK": {
              "allowComments": false
            }
          }
        }
      }
    },
    "isDraft": false
  }
}
```

### Example 2: Approving & Rejecting Pool Items
```json
{
  "name": "approve_posts",
  "arguments": {
    "postIds": ["post_123"],
    "scheduleMode": "SCHEDULE_APPROVED"
  }
}
```
```json
{
  "name": "reject_posts",
  "arguments": {
    "postIds": ["post_999"],
    "reason": "Missing brand hashtag."
  }
}
```

## Media verification

For 18+ uploads, include `meta.isNsfw: true` in the initial JSON to apply the 18+ library tag. Use `POST /api/media/upload` with `posts:write`, PUT raw bytes with the returned headers including `If-None-Match: *` and no bearer token, then call `finalize_media`. Poll `get_media_status` with `posts:read` and a deadline. Verification runs independently of posts. Wait for `LIVE` before using `send_message` with `inbox:write`, `messageData.message` and optional structured `messageData.media`. See https://docs.posttu.com/guides/media-uploads
