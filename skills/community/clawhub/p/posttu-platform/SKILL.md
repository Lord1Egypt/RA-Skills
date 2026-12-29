---
name: posttu-platform
description: "Manage connected platform channel accounts through Posttu's v1 platform APIs. Use this skill when the user wants to act on their own connected Mastodon, LinkedIn, Instagram, Bluesky, Facebook, Fanvue, Fansly, OnlyFans, Twitter, TikTok, Threads, YouTube, Pinterest, Reddit, Profile, RedGifs, Snapchat, Google Business accounts: read posts, comments, DMs and analytics; publish, edit or delete platform-native content; send direct messages; manage boards, vaults, walls, lists, fans, subscriptions, wallets and monetization. Requires connected channels and platform scopes (unlike public scraping)."
---

# Posttu Platform APIs Unified Skill

This skill teaches the agent how to operate **connected platform channels** via Posttu's v1 platform API — both through **MCP Tool Calling** and direct **HTTP REST** execution. Operations act on the authenticated creator/business account behind each connected channel.

Use `fanvue_fans_insights` with `channelId`, `creatorUserUuid` and `userUuid`. The OnlyFans aliases `onlyfans_fans_block` and `onlyfans_fans_restrict` list blocked or restricted fans using `onlyfans:read`. They leave access unchanged.

Use the listed REST method for each read. Simple lookups and paginated lists use GET. Reports, searches and structured filters use POST. Params describe MCP inputs. For REST use the query or body fields in the endpoint reference. Check `success`, `code`, `requestId` and any `outcomes`. Never automatically replay a partial or unconfirmed write. [Read and error handling](https://docs.posttu.com/api-reference/overview#read-connected-accounts-and-posts).

For a platform write, pass an optional `idempotencyKey` in MCP or the `Idempotency-Key` header in REST. Keep the key and payload identical for one approved intent. A separately approved repeat needs a new key. Reads do not use keys.

## When to use this skill

- The user asks to read or act on data from one of their **connected** platform accounts (posts, comments, DMs, analytics, monetization).
- The target operation is account-scoped (publishing, deleting, replying, messaging, vault/wallet/subscription management).
- For **public, unauthenticated data** (any profile's videos, comments, search), use the `posttu-scraper` skill instead. For **Posttu workspace objects** (posts calendar, unified inbox, workflows, tags), use the `posttu` skill instead.

## Prerequisites

1. The platform channel must be connected in the Posttu workspace.
2. The API key / OAuth token must include the platform scope(s) used by the tool (`<platform>:read` / `<platform>:write`), or `mcp:full` for full access.

## References

Progressive disclosure: read only the reference file for the platform in question.

### Mastodon (38 tools)
- **[mastodon.md](references/mastodon.md)**

### LinkedIn (19 tools)
- **[linkedin.md](references/linkedin.md)**

### Instagram (19 tools)
- **[instagram.md](references/instagram.md)**

### Bluesky (23 tools)
- **[bluesky.md](references/bluesky.md)**

### Facebook (22 tools)
- **[facebook.md](references/facebook.md)**

### Fanvue (103 tools)
- **[fanvue.md](references/fanvue.md)**

### Fansly (82 tools)
- **[fansly.md](references/fansly.md)**

### OnlyFans (29 tools)
- **[onlyfans.md](references/onlyfans.md)**

### Twitter (15 tools)
- **[twitter.md](references/twitter.md)**

### TikTok (18 tools)
- **[tiktok.md](references/tiktok.md)**

### Threads (17 tools)
- **[threads.md](references/threads.md)**

### YouTube (8 tools)
- **[youtube.md](references/youtube.md)**

### Pinterest (22 tools)
- **[pinterest.md](references/pinterest.md)**

### Reddit (19 tools)
- **[reddit.md](references/reddit.md)**

### Profile (1 tools)
- **[profile.md](references/profile.md)**

### RedGifs (12 tools)
- **[redgifs.md](references/redgifs.md)**

### Snapchat (14 tools)
- **[snapchat.md](references/snapchat.md)**

### Google Business (11 tools)
- **[google-business.md](references/google-business.md)**
