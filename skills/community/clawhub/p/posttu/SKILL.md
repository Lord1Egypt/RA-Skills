---
name: posttu
description: "Unified social media API, scheduler, unified inbox, social listening, and workflow automation skill for Posttu (650+ MCP tools & @posttu/sdk across 18+ channels including OnlyFans, Fansly, Fanvue, X, Instagram, TikTok, LinkedIn, and YouTube). Use this skill when the user wants to: (1) List connected channels, finalize media, or draft, schedule, update, delete, bulk-upload, approve, or reject social media posts, (2) View calendar schedules or manage and attach custom workspace tags, (3) Inspect, read, pin, prioritize, archive, moderate, or reply to direct messages, Mass DMs, comments, and mentions in the unified inbox or track social listening keywords and sentiment, (4) Create, configure, publish, activate, test, or monitor automation workflows and integration pieces."
---

# Posttu Workspace Unified Skill

This central gateway teaches the agent how to operate the Posttu **social media API** workspace across **18+ platforms** via **650+ MCP tools** (`https://posttu.com/api/v1/mcp`, supporting MCP `2026-07-28` and `2025-11-25` Streamable HTTP), direct **HTTP REST API endpoints** (`https://posttu.com/api/v1/*`), and the first-party **TypeScript SDK (`@posttu/sdk`)** and CLI (`@posttu/cli`). Full docs: [docs.posttu.com](https://docs.posttu.com/mcp-server).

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

### 4. Unified Inbox & Social Listening (17 tools)
Reading direct messages, comments, mentions, and reviews; sending DMs, comments, and mass messages; moderating items; and configuring social listening keyword monitors and analytics:
- Read **[inbox.md](references/inbox.md)**

### 5. Simple Automations & Workflows (27 tools)
Browsing Simple Automation templates (Auto-Plug, IG/FB Comment-to-DM, Auto-Repost, Auto-Repurpose, Moderation, Auto-Cleanup), creating/updating/dry-running/attaching rules across Global, Channel, and Post scopes, converting Simple Automations to DAG flows, and managing full node-based workflows:
- Read **[workflows.md](references/workflows.md)**

### 6. Connected Platform APIs (`posttu-platform` skill)
For platform-native operations on **connected platform channels** (Mastodon, LinkedIn, Instagram, Bluesky, Facebook, Fanvue, Fansly, OnlyFans, X/Twitter, TikTok, Threads, YouTube, Pinterest, Reddit, RedGifs, Snapchat, Google Business, Profile), switch to the **`posttu-platform`** skill.

### 7. Public Social Media Scrapers (`posttu-scraper` skill)
For **public, unauthenticated** profile, post, video, comment, or search scraping across 27+ platforms, switch to the **`posttu-scraper`** skill.

### 8. Workspace webhook subscriptions (7 tools)

Read [webhooks.md](references/webhooks.md) for event discovery, private samples, HTTPS receivers, pausing, resuming and removal. Confirm the destination and event selection before forwarding workspace data.
