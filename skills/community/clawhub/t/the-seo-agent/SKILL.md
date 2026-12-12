---
name: the-seo-agent
description: Connect any AI agent to The SEO Agent (theseoagent.ai) over OAuth 2.1 remote MCP for live Google Search Console rankings and quick wins, technical SEO audits, real monthly keyword search volume, AI search visibility scans, brand-aligned article briefs, workspace drafts, and confirmed CMS publishing.
homepage: https://www.theseoagent.ai/connect/mcp
---

# The SEO Agent

The SEO Agent (`https://www.theseoagent.ai`) is an automated SEO and AI search visibility platform with a live remote MCP server (`https://www.theseoagent.ai/mcp`) exposing 23 read and write tools and zero delete tools.

## Remote MCP Endpoint & Auth

- **Endpoint (Streamable HTTP):** `https://www.theseoagent.ai/mcp`
- **Auth:** OAuth 2.1 + PKCE S256 + RFC 7591 Dynamic Client Registration + CIMD
- **OAuth Protected Resource Metadata:** `https://www.theseoagent.ai/.well-known/oauth-protected-resource`
- **OAuth Authorization Server Metadata:** `https://www.theseoagent.ai/.well-known/oauth-authorization-server`
- **Docs & Setup:** `https://www.theseoagent.ai/connect/mcp`
- **Pricing:** Paid workspace required for live data and publishing (Start for US$1 for a 3-day trial, then US$99/month; cancel anytime in one click).
- **Support:** `jeremy@theseoagent.ai` | **Privacy:** `https://www.theseoagent.ai/privacy` | **Terms:** `https://www.theseoagent.ai/terms`

## 1-Line Install Instructions

- **Claude (Web, Desktop, Cowork):** Install in one click from the official Claude Directory: `https://claude.ai/directory/connectors/the-seo-agent`
- **Claude Code:** `claude mcp add --transport http the-seo-agent https://www.theseoagent.ai/mcp`
- **ChatGPT:** Open Settings -> Apps & Connectors -> Create -> set MCP Server URL to `https://www.theseoagent.ai/mcp` (OAuth auto-discovered)
- **OpenClaw:** `clawhub install the-seo-agent` or register Streamable HTTP MCP server `https://www.theseoagent.ai/mcp`
- **Hermes:** Load `https://www.theseoagent.ai/SKILL.md` and connect remote MCP server `https://www.theseoagent.ai/mcp`
- **Dots:** Add remote Streamable HTTP MCP server `https://www.theseoagent.ai/mcp` or import `https://www.theseoagent.ai/SKILL.md`
- **Instinct:** Add remote Streamable HTTP MCP server `https://www.theseoagent.ai/mcp` or import `https://www.theseoagent.ai/SKILL.md`
- **Codex:** `codex mcp add the-seo-agent --url https://www.theseoagent.ai/mcp`
- **Cursor:** Add `{ "mcpServers": { "the-seo-agent": { "url": "https://www.theseoagent.ai/mcp" } } }` to `.cursor/mcp.json`
- **Stdio fallback (legacy local clients):** `THESEOAGENT_API_KEY=sk_live_... npx -y theseoagent-mcp`

## Exact Live Remote MCP Tools (23 Tools, 0 Delete Tools)

### Read-Only Workspace, Audit, Search Console & AI Visibility Tools (15)

1. `get_workspace_status` - Fast overview of connected site(s): latest audit score, scan findings, content plan count, recent articles, AI visibility snapshot, Search Console/GA4/CMS status, and running jobs. Start here for context.
2. `get_site_settings` - Read site profile and writing rules: domain, target country/language, business description, audiences, competitors, brand voice, article length preset, auto-publish setting, and custom instructions.
3. `get_connections` - Check status of Google Search Console, Google Analytics (GA4), and connected CMS publishing destinations (WordPress, Webflow, Shopify, Ghost, Wix, Framer, or Webhook), plus connect URLs.
4. `research_keywords` - Look up real monthly search volume, keyword difficulty (0-100), CPC, and search intent for up to 25 keywords in the site market, flagging terms already in the content plan.
5. `get_content_plan` - List upcoming scheduled articles in the content calendar with target keyword, monthly search volume, difficulty, search intent, article subtype, rationale, and scheduled date.
6. `get_site_pages` - List known crawled URLs and titles on the site so you pick verified internal links and avoid topic duplication.
7. `get_article_brief` - Assemble a complete SEO writing brief in one call: brand voice, target audience, standing writing instructions, keyword metrics, verified internal links from the site, and overlapping existing articles.
8. `list_articles` - List drafted, in-progress, and published articles in the workspace, newest first, with status, word count, and live published URLs.
9. `get_article` - Fetch one article with its full Markdown body, meta description, tags, published URL, and recent publish attempts (returns most recent article if `article_id` is omitted).
10. `get_site_audit` - Read the latest full technical and content SEO audit: overall score, headline diagnosis, prioritized quick wins, title tag rewrites, technical checks, AI search readiness, competitor overlap, and shareable report link.
11. `get_search_performance` - Get Google Search Console clicks, impressions, CTR, average position, period-over-period change, daily trend, and GA4 organic sessions for the last 7 or 28 days.
12. `get_search_breakdown` - Break down Google Search Console clicks, impressions, CTR, and average position by search query or landing page URL with optional substring filtering.
13. `get_seo_opportunities` - Return prioritized Google Search Console opportunities: `striking_distance` (page-2 rankings ready to climb), `ctr_gap` (high impressions, weak CTR), and `decay` (pages losing clicks), linked to workspace `article_id` when editable.
14. `get_ai_visibility` - Read the latest AI answer engine visibility scan: how often the site is cited for buyer-intent prompts, which competitors appear instead, and per-prompt results.
15. `get_job_status` - Check progress of a running site audit, article generation, or keyword plan build job by `job_id`.

### Write, Planning, Drafting & Confirmed Publishing Tools (8)

16. `update_site_settings` - Update business description, target audiences, competitors, brand voice, article style, word count preset (`short`/`standard`/`long`), global writing instructions, keyword instructions, target country/language, or blog URL.
17. `add_to_plan` - Schedule a keyword on the content calendar with optional custom title, angle guide, writing instructions, and scheduled date (auto-enriches search metrics).
18. `update_plan_item` - Edit the title, editorial guide, custom instructions, or scheduled date of an upcoming content plan item.
19. `save_article` - Save an article drafted in chat into the workspace as a draft (sanitized HTML and word count generated automatically). Does not publish live until `publish_article` is confirmed.
20. `generate_article` - Queue the full researched, source-checked SEO article pipeline in the background (2-4 minutes). Requires explicit `keyword`, `plan_item_id`, or `next_planned: true`. Poll with `get_job_status`.
21. `edit_article` - Update the title, meta description, excerpt, Markdown body, slug (drafts only), or tags of an existing workspace article.
22. `publish_article` - Preview or publish a workspace draft (or republish an updated article) to the connected CMS (WordPress, Webflow, Shopify, Ghost, Wix, Framer, or Webhook).
23. `start_site_audit` - Start a comprehensive technical, content, and ranking audit (1-2 minutes). Reuses a fresh audit under 24 hours old unless `force: true`. Poll with `get_job_status`.

## Core Agent Workflows

1. **Weekly SEO Pulse & Quick Wins:** Call `get_workspace_status`, `get_search_performance`, `get_seo_opportunities`, and `get_ai_visibility`. Report only verified numbers returned by tools; never guess traffic, volume, or rankings.
2. **Page-2 & Low-CTR Refresh:** Call `get_seo_opportunities` -> `get_article` (or `get_site_pages`) -> propose exact title, heading, and internal link improvements -> `edit_article` (draft/update in workspace) -> follow the explicit publish confirmation rule below before pushing live.
3. **New Brand-Aligned SEO Article:** Call `research_keywords` -> `get_article_brief` (pulls brand voice, verified internal URLs, and duplicate checks in one call) -> draft in Markdown using only verified internal links -> `save_article` (or queue the background pipeline via `generate_article`).

## Hard Safety & Confirmation Rules

- **Explicit Confirmation Required for `publish_article`:** Never publish live in one blind call. Always call `publish_article` with `confirm: false` first to preview the target article, site, connected CMS destination(s), and receive a 10-minute `confirmation_token`. Show the destination details to the user and wait for explicit human confirmation before calling `publish_article` with `confirm: true` and that `confirmation_token`.
- **Zero Destructive Deletions:** No `delete_*` or billing-mutation tools exist. Articles and sites cannot be deleted over MCP.
- **Grounded Metrics Only:** Cite only numbers returned directly by tools (`research_keywords`, `get_search_performance`, `get_search_breakdown`, `get_seo_opportunities`, `get_site_audit`, `get_ai_visibility`). Never fabricate search volume, impressions, or rankings.
