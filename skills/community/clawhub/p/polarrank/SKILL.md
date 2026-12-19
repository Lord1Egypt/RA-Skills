---
name: polarrank
description: Use Polar Rank from an agent to find out whether ChatGPT, Gemini and Perplexity recommend a website, who they name instead and which pages they cite, then plan keywords, have Polar Rank write articles, approve them and publish them to WordPress, Shopify, Webflow, Framer, Next.js or GitHub. Use when the user asks whether AI assistants recommend their business, why a competitor gets named, to track AI visibility or LLM share of voice, to write or publish SEO articles with Polar Rank, or to report AI visibility to an agency client.
metadata:
  last-updated: "2026-12-17"
  homepage: https://polarrank.ai/mcp
---

# Polar Rank

Polar Rank's MCP server is at `https://polarrank.ai/api/mcp` (OAuth, or `Authorization: Bearer rp_live_...`). If the tools are not connected, ask the user to add that URL as a connector, or to set `POLARRANK_API_KEY` for the local server in this repo.

## Which tool for which question

- "Does ChatGPT recommend us?" → `check_ai_visibility` with the domain. It takes about a minute and is limited to 3 new checks a day; reuse a saved result with `get_visibility_snapshot` when one exists.
- "Who gets named instead, and why?" → `get_gaps` (brands named, pages cited per question), then `get_citation_gaps` for answers that never cite the site.
- "Is it getting better?" → `compare_visibility` (needs at least two checks) or `get_results`.
- "Which lists should mention us?" → `list_citation_opportunities`, then `prepare_outreach` for one list. It only drafts. Never send, and ask the user before any outreach.
- "Write about X" → `add_keywords` or `polarrank_keywords_add`, then `create_articles` / `polarrank_articles_generate`. Each article uses one from the monthly quota; check `whoami` first if quota matters.
- "Publish it" → `list_articles`, show the user the draft, `approve`, then `publish`. Publishing goes live on the user's site: confirm with the user first.
- Agencies → `list_clients`, `client_report`.

## Rules

- Start with `whoami` or `sites_list` to get ids; every site tool needs `site_id`.
- Report brands and cited URLs exactly as returned. Do not invent rankings, traffic or guarantees.
- Never publish, approve or prepare outreach without the user's go-ahead in this conversation.
