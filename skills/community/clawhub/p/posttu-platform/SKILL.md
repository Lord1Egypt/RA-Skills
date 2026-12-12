---
name: posttu-platform
description: "Operate connected creator and social media API accounts through Posttu's v1 platform APIs, 650+ MCP tools, and @posttu/sdk: OnlyFans API (Mass DM, vaults, fans), Fansly API (direct messaging, walls, tiers, earnings), Fanvue API (104 endpoints, Mass DM, webhooks), plus connected X/Twitter, Instagram, TikTok, LinkedIn, YouTube, Threads, Bluesky, Facebook, Pinterest, Reddit, Snapchat, Mastodon, Google Business, and RedGIFs accounts. Use this skill when the user wants to act on their own connected channels: read posts, comments, DMs, and analytics; publish, edit, or delete platform-native content; send direct messages or Mass DM broadcasts; manage boards, vaults, walls, lists, fans, subscriptions, wallets, and monetization. Requires connected channels and platform scopes (unlike public scraping)."
---

# Posttu Platform APIs Unified Skill

This skill teaches the agent how to operate **18+ connected social and creator channels** via Posttu's **social media API** — including the **OnlyFans API** (24 REST endpoints & MCP tools), **Fansly API** (76 REST endpoints / 75 MCP tools), and **Fanvue API** (104 REST endpoints, MCP tools & webhooks) — through **MCP Tool Calling** (`https://posttu.com/api/v1/mcp`), direct **HTTP REST** execution (`https://posttu.com/api/v1/*`), or the **`@posttu/sdk`** TypeScript SDK. Operations act on the authenticated creator or business account behind each connected channel. Full docs: [docs.posttu.com](https://docs.posttu.com/mcp-server).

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

### Fanvue (104 tools)
- **[fanvue.md](references/fanvue.md)**

### Fansly (75 tools)
- **[fansly.md](references/fansly.md)**

### OnlyFans (24 tools)
- **[onlyfans.md](references/onlyfans.md)**

### Twitter (15 tools)
- **[twitter.md](references/twitter.md)**

### TikTok (13 tools)
- **[tiktok.md](references/tiktok.md)**

### Threads (17 tools)
- **[threads.md](references/threads.md)**

### YouTube (8 tools)
- **[youtube.md](references/youtube.md)**

### Pinterest (22 tools)
- **[pinterest.md](references/pinterest.md)**

### Reddit (19 tools)
- **[reddit.md](references/reddit.md)**

### Profile (1 tool)
- **[profile.md](references/profile.md)**

### RedGifs (12 tools)
- **[redgifs.md](references/redgifs.md)**

### Snapchat (14 tools)
- **[snapchat.md](references/snapchat.md)**

### Google Business (11 tools)
- **[google-business.md](references/google-business.md)**
