---
name: cherrybook-coffee
description: >-
  Search live in-stock specialty coffees from independent roasters on
  Cherrybook Coffee (ships to US addresses), filter recent shop arrivals, pair
  compatible bags from one roaster for single-parcel shipping, search brewing
  gear, look up deterministic Brew Lab grinder starting settings, and build
  reviewable Cherrybook checkout cart links.
license: MIT
metadata:
  author: cherrybookcoffee
  version: "1.3.0"
  homepage: https://cherrybookcoffee.com/ai
  mcp_url: https://mcp.cherrybookcoffee.com/mcp
---

# Cherrybook Coffee Shopping & Brew Lab Skill

Use this skill whenever a user wants to discover, compare, dial in, or restock specialty coffee or brewing gear from **Cherrybook Coffee** (`https://cherrybookcoffee.com`).

## Live Public Interfaces (No API Key Required)

- **Remote MCP Server (Streamable HTTP):** `https://mcp.cherrybookcoffee.com/mcp`
- **Claude Connector Directory:** `https://claude.ai/directory/cherrybook-coffee`
- **MCP Server Card:** `https://cherrybookcoffee.com/.well-known/mcp`
- **Agent Discovery Card:** `https://cherrybookcoffee.com/.well-known/agent-card.json`
- **Universal Commerce Protocol (UCP, eligible returnable gear):** `https://cherrybookcoffee.com/.well-known/ucp`
- **Live JSON Catalog (coffees & gear):** `https://cherrybookcoffee.com/catalog.json`
- **Full Markdown Catalog:** `https://cherrybookcoffee.com/llms-full.txt`
- **Catalog Directory:** `https://cherrybookcoffee.com/llms.txt`
- **Human & Agent Setup Hub (including Gemini custom Connected App setup):** `https://cherrybookcoffee.com/ai`

## Remote MCP Tools (`https://mcp.cherrybookcoffee.com/mcp`)

All eight tools are read-only, idempotent, and backed by live shop stock:

1. `find_coffees` - Search in-stock specialty coffees by plain-language query, origin country, process, roaster-stated roast level, tasting notes, decaf, `arrived_within_days` (1 to 30 days for bags that arrived in or returned to the shop recently), and max bag price. Returns factual bag cards, cost per 15 g cup, and peer price comparisons. When filtering by `roast`, checks roaster-stated roasts only and reports `omitted_without_stated_roast` when unstated lots match the other filters.
2. `get_coffee` - Read full facts for one coffee by slug or `cherrybookcoffee.com` URL. For retired or sold-out Cherrybook coffees, returns the closest in-stock alternatives.
3. `find_similar_coffees` - Find in-stock coffees similar to a coffee the user names, with shared traits and differences.
4. `find_free_shipping_pair` - Given a coffee slug or URL, return taste- and roast-compatible in-stock bags from the same roaster together with confirmed free-shipping thresholds or single-bag US shipping quotes so bags ship in one parcel.
5. `find_gear` - Search live in-stock specialty brewing gear (grinders, espresso machines, drippers, filters, scales, kettles, brew water) by words, category, and budget, returning hardware `brand` and fulfilling `seller`.
6. `get_brew_recipe` - Look up deterministic Brew Lab starting grind settings and target brew times for supported specialty grinders (such as Fellow Ode Gen 2 stock & SSP MP burrs, Turin DF54/DF64/DF83, 1Zpresso ZP6/K-Ultra, Comandante C40, Niche Zero, Baratza Encore/Encore ESP, and Timemore Sculptor), surfacing sibling burr charts via `other_variants`.
7. `build_cart_link` - Resolve up to 4 in-stock coffee or gear slugs into one reviewable `https://checkout.cherrybookcoffee.com/cart/...` link with itemized totals and per-roaster parcel shipping status. Does not place an order or collect payment.
8. `get_shop_info` - Read Cherrybook's US-only shipping, cancellation, and refund policy verbatim from the policy page.

## Browser-Only WebMCP Tools (`cherrybookcoffee.com`)

When an in-browser WebMCP agent is actively browsing a `cherrybookcoffee.com` product or shop page, the storefront also exposes browser-only tools (`cherrybook_get_product`, `cherrybook_add_to_cart`, `cherrybook_get_cart`). These tools run only inside the user's browser session on `cherrybookcoffee.com` and are not exposed on the remote MCP endpoint.

## Recommended Agent Workflow

1. **Discover:** Call `find_coffees` with the user's flavor, origin, process, roast, decaf, `arrived_within_days`, or price criteria. If `roast` excludes unstated lots (`omitted_without_stated_roast > 0`), mention that clearly or run a follow-up without `roast` rather than guessing roast levels.
2. **Optimize shipping:** Call `find_free_shipping_pair` on the user's favorite pick to find a compatible second bag from the same roaster to ship in one parcel or clear that roaster's free-shipping threshold.
3. **Add brew guidance:** If the user names a grinder, call `get_brew_recipe` for deterministic starting settings (check `other_variants` if they use aftermarket burrs such as Fellow Ode Gen 2 SSP MP).
4. **Hand off to human checkout:** Call `build_cart_link` and share the returned `checkout.cherrybookcoffee.com` cart link along with itemized prices and shipping terms so the user reviews and completes payment themselves.

## Non-MCP Fallback

If your runtime cannot connect to an MCP server, fetch `https://cherrybookcoffee.com/catalog.json` (live prices, sale prices, effective price per ounce, stock, variants, and shipping rules) or `https://cherrybookcoffee.com/llms-full.txt`, and link the user directly to each product's `cherrybookcoffee.com` URL.

## Store Rules & Buyer Safety

- Cherrybook ships to **US addresses only**.
- Each roaster or equipment seller ships its own parcel directly. Multiple roasters can be checked out in one cart, and pairing bags from one roaster keeps them in one parcel.
- Never invent roast levels, tasting notes, discounts, or shipping thresholds that are not returned by Cherrybook's tools or catalog.
- Never submit payment autonomously without explicit buyer review and approval.
