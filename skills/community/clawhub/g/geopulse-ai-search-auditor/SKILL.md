---
name: geopulse-ai-search-auditor
description: Audit HTML, robots.txt, and llms.txt locally for ChatGPT, Perplexity, and AI Overviews visibility—checking AI bot blocks, JSON-LD schema, and citable facts.
---

# GEO-Pulse — AI Search (ChatGPT & Perplexity) Visibility Auditor

Make sure ChatGPT, Perplexity, Claude, and Google AI Overviews actually recommend and cite your site. GEO-Pulse runs a zero-dependency Python 3 analyzer (`scripts/geo_audit.py`) locally on website directories or HTML files to produce a **0–100 AI Search Visibility (GEO) Score**.

## When to Use This Skill
- Optimizing a SaaS, agency, local business, or docs site to get cited in ChatGPT Search, Perplexity, and Google AI Overviews.
- Checking whether `robots.txt` accidentally blocks `GPTBot`, `OAI-SearchBot`, `PerplexityBot`, or `ClaudeBot`.
- Generating a clean `/llms.txt` file and `FAQPage` / `Organization` / `Product` JSON-LD schema.

## Workflow
1. Run the deterministic GEO auditor on the site folder or HTML page:
   ```bash
   python scripts/geo_audit.py <site-dir-or-html>
   ```
2. Review the **0–100 GEO Score**, verdict (`AI_CITATION_READY`, `NEEDS_GEO_OPTIMIZATION`, or `INVISIBLE_TO_AI_SEARCH`), `blocked_ai_bots`, `has_llms_txt`, and `schemas_detected`.
3. Deliver an actionable **GEO Upgrade Pack**:
   - Exact `robots.txt` allow rules for AI search bots.
   - Ready-to-paste `/llms.txt` Markdown index.
   - Valid JSON-LD (`Organization` + `FAQPage` / `Product`) snippet and 3 answer-first Q&A sections with concrete stats.
