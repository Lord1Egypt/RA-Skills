---
name: posttu
description: "Use Posttu for social media scheduling, calendar, channels, uploads, drafts, tags, approvals, advanced inbox search, Mass DMs, comments, listening, workflows and webhooks. Use Clipper to find recordings and podcast episodes, inspect transcripts and scenes, estimate credits, edit and render private videos, review translations, prepare drafts, compare published clips and propose recurring clipping rules. Supports MCP, REST and @posttu/sdk across platforms including X, LinkedIn, Instagram, TikTok, YouTube, OnlyFans, Fansly and Fanvue."
---

# Posttu Workspace Unified Skill

Use [Full MCP](https://docs.posttu.com/mcp-server) at `https://posttu.com/api/v1/mcp` for up to **763 tools** or [Simple MCP](https://docs.posttu.com/mcp-simple) at `https://posttu.com/api/v1/mcp/simple` for up to **81 tools**. Both support Streamable HTTP with MCP `2026-07-28` and `2025-11-25`. Call `tools/list` and follow `nextCursor` for the current connection. REST clients use `https://posttu.com/api/v1`, `@posttu/sdk` or `@posttu/cli`.

## Clipper recordings and private drafts

Read [clipper.md](references/clipper.md) for all 46 Full and 28 Simple Clipper tools, 47 REST actions and their grants. Request `clipper:read` explicitly. Wildcards and `mcp:full` leave Clipper disabled. Only request content access when needed. Use the exact approved credit maximum for generation. Keep one `idempotencyKey` per write, recover lost receipts with `find_clipper_operation`, and confirm the reviewed destinations and copy before saving unscheduled drafts.

## Verify publication before sending again

Confirm the intended channels, timing and any paid action first. Send a stable `idempotencyKey` with MCP `create_post`, `send_message` or `bulk_upload_posts`. For REST, send the `Idempotency-Key` header with `POST /api/v1/posts/create`, `POST /api/v1/inbox/send-message` or `POST /api/v1/posts/bulk`. Keep the same key and payload across transport retries. These three MCP tools default to the same receipt for identical inputs for 24 hours. MCP `send_comment` and all connected platform writes accept an optional `idempotencyKey` with no default. In REST, supply `Idempotency-Key` on `POST /api/v1/inbox/send-comment` or the platform write route. Reads do not need a key. Use a new key only for a separately authorized send. Set `postDetails.base.publishDeadline` to an ISO timestamp after the first attempt when timing matters.

Save every receipt ID. Acceptance confirms the request only. With `posts:read`, call `get_post` and match the ID in `data.posts`, or use `list_posts` with `ids` for up to 100 IDs. Inspect each destination and reply. Only `publishing.phase = published` confirms publication. Report the safe reason, `nextAttemptAt` and `nextAction`. A retry can have legacy `postStatus = SCHEDULED`. Use `phase = delayed` to find retries and delays. For changes, use `updatedSince` with the returned cursor. Bound polling with `checkAfter` and a deadline. Never promise a follow-up unless it can run.

For uncertain sends, check `get_message_history`. For a bulk receipt, pass `bulkUploadGroupId` to `get_bulk_upload_status` as `groupId`. On HTTP 429, respect `retryAfterSeconds`.

On partial dispatch, a timeout or `action = reconcile`, keep the existing IDs and check each destination before any other write. Never repeat the batch. If access is missing, ask the user to check the dashboard. To stop retries after confirmation, call `move_post_to_draft` with one `postId`, `isMultiPost: false` and the latest `publishing.revision` as `expectedRevision`. Refetch on conflict. See [Publishing status](https://docs.posttu.com/guides/publishing-status).

## Progressive Disclosure References

Posttu workspace operations are split into domain-specific reference guides to keep token usage lean. Read only the reference file relevant to the user's intent:

### 0. Direct HTTP REST & MCP Connection Guide
Authentication (Developer API Keys & OAuth 2.1 / RFC 9728), headers, pagination, and HTTP error formats:
- Read **[api-guide.md](references/api-guide.md)**

### 1. Posts, Channels, Media & Publishing (13 tools)
Discovering connected channels, finalizing media uploads, drafting, scheduling, updating, deleting, bulk uploading, approving, rejecting, reverting posts to drafts, and generating Fansly permission payloads:
- Read **[posts.md](references/posts.md)**

### 2. Calendar Schedules (1 tool)
Retrieving structured chronological calendar schedules across channels:
- Read **[calendar.md](references/calendar.md)**

### 3. Tag Management (5 tools)
Listing, creating, updating, deleting tags, and attaching or removing tags on posts, inbox items, conversations, workflows, or media:
- Read **[tags.md](references/tags.md)**

### 4. Unified Inbox & Social Listening (27 tools)
Use `search_inbox` with `inbox:read` on either MCP profile for natural language and operators. Use `list_inbox` to browse conversations. The reference also covers replies, moderation and listening monitors.
- Read **[inbox.md](references/inbox.md)**

### 5. Simple Automations & Workflows (28 tools)
Browsing Simple Automation templates (Auto-Plug, IG/FB Comment-to-DM, Auto-Repost, Auto-Repurpose, Moderation, Auto-Cleanup), creating/updating/dry-running/attaching rules across Global, Channel, and Post scopes, converting Simple Automations to DAG flows, and managing full node-based workflows:
- Read **[workflows.md](references/workflows.md)**

### 6. Connected Platform APIs (`posttu-platform` skill)
For platform-native operations on **connected platform channels** (Mastodon, LinkedIn, Instagram, Bluesky, Facebook, Fanvue, Fansly, OnlyFans, X/Twitter, TikTok, Threads, YouTube, Pinterest, Reddit, RedGifs, Snapchat, Google Business, Profile), switch to the **`posttu-platform`** skill.

### 7. Public Social Media Scrapers (`posttu-scraper` skill)
For **public, unauthenticated** profile, post, video, comment, or search scraping across 27+ platforms, switch to the **`posttu-scraper`** skill.

### 8. Workspace webhook subscriptions (7 tools)

Read [webhooks.md](references/webhooks.md) for event discovery, private samples, HTTPS receivers, pausing, resuming and removal. Confirm the destination and event selection before forwarding workspace data.

## TikTok music

Use `tiktok_music_search` or `tiktok_music_trending` with a connected channel and `tiktok:read`. Use a returned `clips[].clipId` string in `other.TIKTOK.music` with mode `track`. For photos, mode `auto` lets TikTok choose. For manual completion set `isDirectPost` to false and clear music. [Examples](https://docs.posttu.com/api-reference/tiktok/overview).
