---
name: ygift-telegram-gifts
description: Check Telegram collectible gift prices (Stars, TON, USD), rarity, floor history, recent sales, market movers, and cheapest listings via YGift (GiftChecker) MCP.
---

# YGift (GiftChecker) — Telegram Collectible Gifts MCP

Connect to `https://ygift.app/mcp` (Streamable HTTP, public, read-only, zero auth, 16 tools).

## When to use

Use whenever a user asks about:
- Telegram collectible / upgraded gift prices (e.g., Plush Pepe, Durov's Cap, Heart Locket, Toy Bear) in Stars, TON, or USD (`get_gift`, `get_collection`, `get_model`, `get_backdrop`, `get_symbol`, `price_in`)
- Rarity, recent sales, floor price history, market movers, or overview (`recent_sales`, `price_history`, `market_movers`, `market_overview`, `top_collections`, `recent_crafts`)
- Cheapest live listings across Telegram Market & Portals (`where_to_buy`)
- Comparing multiple gifts or collections (`compare`, `search`)
- Public gift portfolio valuation for a Telegram `@username` (`get_portfolio`)

## Notes

- All 16 tools are strictly read-only (`readOnlyHint: true`) — no buying, selling, or wallet access.
- Supports both English and Russian gift/collection names natively.
- Always link canonical `https://ygift.app` pages returned by the tools.
