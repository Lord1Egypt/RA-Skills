---
name: posttu-scraper
description: "Public social media scraper API and MCP skill for TikTok scraper, Instagram scraper, YouTube scraper & transcripts, X (Twitter) scraper, Reddit scraper, LinkedIn, Facebook, and 27+ networks without requiring OAuth channel connections. Use this skill when the user wants social listening data or to fetch public profile details, videos, Reels, comments, posts, followers, transcripts, or search results via Posttu MCP tools, REST endpoints, or @posttu/sdk."
---

# Posttu Scraper Unified Skill

This skill teaches the agent how to run public **social media scraper** queries (including **TikTok**, **Instagram**, **YouTube**, **X/Twitter**, **Reddit**, **LinkedIn**, and **Facebook** across 27+ platforms) using Posttu's **164 public scraper MCP tools** (`scrape_*`) at `https://posttu.com/api/v1/mcp`, REST endpoints (`https://posttu.com/api/v1/scrape/*`), or the **`@posttu/sdk`** TypeScript SDK. Full docs: [docs.posttu.com](https://docs.posttu.com/mcp-reference/scrapers/overview).

## Prerequisites & Scopes

- Requires the `scrape:read` scope (or `mcp:full`) on the Posttu Developer API Key or OAuth 2.1 access token.
- No OAuth social channel connection is required; all endpoints query public social data.
- Scraper calls consume organization scrape credits — bound pagination depth and page sizes, and confirm with the user before running high-volume loops.

Use the unversioned scraper path after `/api/v1/scrape/`. On HTTP 429, wait for `retryAfterSeconds` or the REST `Retry-After` delay. A timeout can still consume credits. Check usage before repeating an expensive request.

## References

For detailed instructions, tool names, and parameter examples, refer to the reference guide:
- **[scrape.md](references/scrape.md)**
