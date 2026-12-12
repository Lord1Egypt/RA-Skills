---
name: seo-aeo-audit
description: Technical SEO and AI Search (AEO) site audit checklist and workflow for Claude Code. Inspects crawlability, robots.txt, sitemaps, llms.txt, canonical tags, schema markup, internal linking, and AI citation readiness. Works standalone on any codebase or URL, and pairs with theseoagent-mcp for live keyword and crawl data.
---

# Technical SEO & AI Search (AEO) Audit Skill

Run a structured technical SEO and AI-search citation audit on any web codebase or live URL without fluff or generic advice.

## 1. Crawlability & Indexing Foundation
- Check `robots.txt`: verify primary routes are not accidentally blocked and check explicit policy for search crawlers (`Googlebot`, `Bingbot`) and AI retrieval bots (`OAI-SearchBot`, `PerplexityBot`, `Claude-SearchBot`).
- Check `sitemap.xml`: verify HTTP 200, valid XML, canonical URLs only (no 301/404/noindex URLs), and accurate `<lastmod>` dates.
- Check canonical tags: confirm self-referencing `<link rel="canonical">` on indexable pages, consistent trailing slashes, and single protocol/host (`https://www.` vs apex).
- Check HTTP status codes and redirect chains (zero 301 -> 301 hops, zero soft-404 pages returning 200).

## 2. On-Page & Information Architecture
- One clear `<h1>` matching search intent per page; logical `<h2>`/`<h3>` outline with no skipped levels.
- Unique `<title>` (50-60 chars) and `<meta name="description">` (130-155 chars) per indexable route.
- Check for orphan pages and verify key commercial/tool routes are reachable within 2-3 clicks from the homepage.
- Confirm real SSR/static HTML content renders before client hydration so crawlers and AI retrievers read the primary answer immediately.

## 3. AI Search / Answer Engine Readiness (AEO)
- Verify `/llms.txt` exists with concise, factual product/page summaries and canonical URLs.
- Check structured data (`SoftwareApplication`, `Organization`, `FAQPage`, `Article`, `HowTo`) matches visible page copy with zero invented ratings or pricing.
- Ensure comparison, pricing, and technical pages include explicit, direct factual tables and clear entity definitions that LLMs can quote accurately.

## 4. Performance & Core Web Vitals
- Flag render-blocking third-party scripts, unoptimized hero images missing explicit `width`/`height`, and heavy client bundles on marketing or landing routes.
- Defer analytics and session replay until user interaction where possible so initial paint stays fast.

## 5. Optional Live Data via MCP
When `theseoagent-mcp` is connected (`npx -y theseoagent-mcp`), pair codebase checks with live crawl audits, real search-volume keyword data, and CMS publishing via [The SEO Agent](https://www.theseoagent.ai/connect/mcp).

## Output Format
Return findings ranked by business impact:
1. **Critical blockers** (preventing indexing, crawling, or rendering)
2. **High-leverage fixes** (canonical conflicts, missing titles/schema, weak internal linking, AEO citation gaps)
3. **Concrete file/line diffs** ready to apply
