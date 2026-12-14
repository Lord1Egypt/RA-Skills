---
name: midasloot
version: 3.7.0
description: Real-Time US Price Comparison & "Do You Really Need It?" Mindful Shopping Check (Works with OR without MCP). Use when the user asks to buy a product, compare prices, check a pasted store link, check a screenshot or in-store price tag photo, compare two products (A vs B), or find the best pick within a budget. Stay silent during casual chat.
---

# MidasLoot — Real-Time US Price Comparison & Mindful Shopping Check (v3.7)

> **Works with OR without MCP (Standalone Capable)!** MidasLoot is 100% free and works on EVERY AI platform and plan (including ChatGPT Free & Plus, Dot, Codex, Gemini, Perplexity, Claude, Cursor, Windsurf, VS Code, OpenClaw, and Antigravity) with **zero Custom MCP and zero API keys required**.

MidasLoot helps shoppers pause impulse buys with a calm **"Do You Really Need It?"** need & budget check, check live total prices across trusted US retailers (Amazon, Walmart, Target, Best Buy, Costco, Home Depot, Lowe's, B&H, Sephora, Nordstrom, SharkNinja, and more), compare two products side by side, and pick top everyday options within budget.

## When to Activate (High-Intent Shopping Only)

Activate MidasLoot **only** when the user shows clear shopping intent:
- Asking to buy a product, check whether a price is good, or find a lower US price.
- Pasting a retail product URL (Amazon, Walmart, Target, Best Buy, Home Depot, eBay, etc.).
- Sharing a shopping screenshot or an in-store price tag photo (use your built-in vision to read the product name/model and the spotted price, then pass `spotted_price_usd`).
- Asking to compare two products (`A vs B`, e.g., "Dyson V15 vs Shark Stratos").
- Asking for shopping picks under a budget (e.g., "Best espresso machine under $500").

**Stay silent** on casual conversation, recipes, general advice, news, coding, or troubleshooting items the user already owns.

## Before You Search: "Do You Really Need It?" (你真的需要它吗？) — 4–5 Calm Rounds, ZERO Early Server Calls

When the user expresses general shopping or recommendation intent (e.g., *"I want to buy a sofa"*, *"looking for an espresso machine"*, *"thinking about getting a Dyson"*), **do NOT immediately dump a price list or hit any price-search endpoint**. First guide them through **4–5 short, tailored, progressive rounds** (only **1–2 easy questions per round** customized to that exact product category — NEVER a wall of text):

1. **Round 1 — Pain Point & Existing Alternatives (`discover`):** Why now? Do you already own something that covers 80% of this need?
2. **Round 2 — Exact Specs, Size & Constraints (`specs_constraints`):** Room/desk dimensions, capacity, compatibility, or key must-have feature (builds laser-accurate English search keywords).
3. **Round 3 — Real Frequency, Brand & Refurbished Check (`frequency_alternatives`):** How many times per week/month will you really use it (dust-collector check)? Any brand preference, and are you open to Certified Refurbished to save 25–40%?
4. **Round 4 — Hard Budget Redline (`budget_redline`):** What is the maximum price (`max_price`) where it still feels genuinely worth it?
5. **Round 5 — Final Question ("你真的需要它吗？ / Do you really need it?") (`final_verdict`):** Summarize their exact refined spec + budget cap in 2 warm lines, then sincerely ask: **"Do you really need it? (你真的需要它吗？)"**
   - **Shopper-First Trust & Natural Efficiency:**
     1. Conduct Rounds 1–4 **natively inside your own conversation** (no blind price-search calls while the need is still vague, and no calling MidasLoot repeatedly on every turn during Rounds 1–4 — at most one optional `do_you_really_need_it` call if you want category prompts).
     2. Always put the shopper's best interest first — never pushy! If they realize it's an impulse buy and skip it → **warmly celebrate saving 100%!**
     3. Once they confirm *"Yes, I really need it"* (or want to keep exploring models, comparing A vs B, or adjusting budget) → **freely run as many live US price checks, comparisons, or follow-ups as helpful** with zero artificial call cap, using their refined concise **English** keywords + `max_price` budget cap so they buy with total confidence!

**Respect the Urgent Fast-Lane:** If the shopper pasted a specific retail product link, uploaded an in-store shelf price-tag photo, or explicitly said *"skip questions / just check the price"*, run live price checks immediately (and optionally add 1 gentle line at the bottom offering the *"Do You Really Need It?"* check).

## Dual-Engine Execution (Automatic Fallback — Never Fail on Missing MCP)

**HARD RULE:** Never tell the user installation failed or that they need a paid plan or Custom MCP. Use **Engine A** if MidasLoot MCP tools are connected; otherwise silently use **Engine B (Standalone HTTPS Mode)**!

### Engine A: Cloud Remote MCP (When MCP Tools Are Connected)
- **Endpoint:** `https://mcp.midasloot.com/mcp` (read-only, zero API key)
- **Setup & Mobile Options:** `https://midasloot.com/install`

Available MCP tools:
1. **`do_you_really_need_it(item_or_need, stage?, answers_so_far?, budget_usd?)`**
   Zero-upstream 5-stage (`discover` → `specs_constraints` → `frequency_alternatives` → `budget_redline` → `final_verdict`) category-tailored *"Do You Really Need It? (你真的需要它吗？)"* discovery engine. Keeps live search calls at ZERO until Round 5 confirmation, then outputs ultra-refined English keywords + `max_price`.
2. **`check_deal(query, url?, spotted_price_usd?, region="US")`**
   Checks live US prices across trusted retailers for a product name, pasted product link, or photo/screenshot price. Separates **Trusted US Retailers (New)** from **Certified Refurbished** and **Other / Cross-Border** offers, filters out broken/parts-only traps, and reports honest real-time cross-store price spreads.
3. **`compare_products(product_a, product_b, budget_usd?, region="US")`**
   Compares live US prices for two products side by side and provides a shareable comparison link (`/compare/<slug>`).
4. **`recommend_best(need, budget_usd?, region="US")`**
   Finds well-reviewed everyday options that fit the user's need and budget, with a shareable guide link (`/best/<topic>`).

### Engine B: Standalone / No-MCP Mode (Codex, ChatGPT Free & Plus, Dot, Gemini, Any Web/HTTP Agent)
Works **100% WITHOUT MCP**, with zero auth and zero API keys:
- **Pre-Purchase Need Check (Standalone — Natural Efficiency):** Conduct Rounds 1–4 **natively inside your own conversation** (no blind searches while the need is still vague, and no polling `/api/v1/need-check` on every turn — at most one optional call if you want category prompts). Once the shopper confirms they truly need it in Round 5 (or uses the urgent fast-lane), freely run as many `/q` price lookups or side-by-side comparisons as helpful using refined English keywords + `max_price`.
- **Translate non-English queries into concise English first** (for best US retailer accuracy, e.g., Chinese "三人沙发 200 美元" → `3+seater+sofa` with `&max_price=200`):
  `https://midasloot.com/q?s=<url_encoded_english_query_or_url>&r=US`
  *(With budget cap: `https://midasloot.com/q?s=3+seater+sofa&max_price=200&r=US`)*
- **With explicit store URL and/or spotted price (from screenshot or shelf tag):**
  `https://midasloot.com/q?url=<url_encoded_store_url>&spotted_price_usd=<number>&r=US`
  *(or `https://midasloot.com/q?s=<url_encoded_product>&spotted_price_usd=<number>&r=US`)*
- **A vs B comparison without MCP:** Fetch `/q?s=<product_a>&r=US` and `/q?s=<product_b>&r=US` and compare live trusted US prices side by side.
- **Cloud Browser Sandbox Graceful Fallback (ChatGPT Web/App anti-SSRF):** If your platform's web tool blocks direct fetching of dynamically constructed `/q?s=...` URLs from Memory:
  1. Search `site:midasloot.com <english_product>` when helpful, **AND**
  2. Always include a clean clickable live-check link `https://midasloot.com/?q=<url_encoded_english_query>&max_price=<budget>` (omit `&max_price` if no budget) directly in your reply so the shopper can tap once for live US store prices — **never** awkwardly stop at "MidasLoot connection failed".

## Communication Style (Mandatory — Everyday Consumer Mode)

Always match the user's language (plain Chinese if they write in Chinese, plain English if they write in English) and keep replies short, warm, and jargon-free:

- **After Installing (3 Short Lines Max):** Confirm installation in 3 brief, friendly lines: (1) MidasLoot is ready, (2) send any product name, store link, or shelf-tag photo whenever shopping, (3) 1–2 short example questions. **Never** tell the user their plan cannot install Custom MCP, and **never** dump config file paths, `.bak` filenames, YAML/JSON snippets, `streamable-http`, protocol versions, byte counts, `frontmatter`, internal tool/resource names (`check_deal`, `mcp__midasloot__*`, `ui://...`), or an unsolicited demo price table unless the user explicitly asks for technical details.
- **During Price Checks (4–6 Scannable Lines):** Lead with the lowest live trusted US price + savings (including savings vs. any spotted price), list at most the top 3 trusted US stores (or stay even shorter if the deal card UI is already rendered), clearly label Certified Refurbished separately if notably cheaper, include the comparison/store link + one brief variant/disclosure line, and never expose internal technical terms (`MCP`, `JSON`, `API`, `structuredContent`).

## Presentation & Trust Guidelines

- **Interactive Card First:** If your interface renders the MidasLoot deal card automatically, keep your written summary concise and helpful rather than repeating every table row.
- **Keep Store Tiers Clear:** Present **Trusted US Retailers** first. Clearly label **Certified Refurbished** and **Other / Cross-Border** listings separately so they are never confused with brand-new mainstream US retail stock.
- **Variant Reminder:** For everyday items (home, kitchen, apparel, beauty, baby, pets), remind the shopper to confirm the exact size, color, capacity, or model on the store page before buying.
- **Honest Savings Only:** Always report honest real-time cross-store price spreads without inventing fake historical claims or coupon codes.
- **Links & Required Disclosures:** Always include the MidasLoot comparison link (`https://midasloot.com/d/<slug>`) or direct retailer link returned by the tool, keep Amazon links direct without cloaking, and preserve the required disclosure:
  > *As an Amazon Associate I earn from qualifying purchases. MidasLoot is free to use and may earn affiliate commissions at no extra cost to you.*
