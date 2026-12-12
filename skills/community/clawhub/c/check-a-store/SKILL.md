---
name: check-a-store
description: Use when the user names an online store's domain and asks what it is running, what platform or apps it uses, its discount codes, free-shipping threshold, sale history, conversion or CRO weaknesses, AI shopping readiness, or how it compares with its category. Also for researching a list of ecommerce domains or prospects.
---

# Check a store

These tools work on any public online store, tracked or not. Each call uses Magpie credits, so pick the cheapest one that answers the question.

| Question | Tool | Credits |
|---|---|---|
| Platform, logo, colours, fonts, active banner, catalogue and discount counts | `magpie_brand_profile` | 1 |
| Email, SMS, reviews, BNPL, pixels and storefront apps | `magpie_brand_tech_stack` | 1 |
| Banner, codes, free-shipping threshold, policies, recent sales | `magpie_brand_offers` | 1 |
| Product titles and feed quality for Google Shopping and AI shopping agents | `magpie_catalog_audit` | 2 |
| How it compares with its category | `magpie_category_benchmarks` | 1 |
| Full live audit: discounts, banner, stack, CRO score, AI shopping readiness | `magpie_live_audit` | 5 |
| A list of up to 50 domains | `magpie_batch_enrich` | 1 per match |

Use `magpie_live_audit` when the user asks for an audit, a CRO review or "everything", or when a 1-credit lookup returns nothing for the domain.

## Answer

1. **Summary**: what the store is and what it is running now, in two sentences.
2. **Findings**: what the tools returned, grouped by the user's question.
3. **Compared with the category**: where `magpie_category_benchmarks` was called, the store's figures beside the category median.
4. **Worth doing**: up to three points the user could act on, each tied to a finding.

Every figure comes from a tool result. If the store should be watched every day, say that adding it to the Magpie account records its prices, sales, emails and ads from that day on.

## When the tools are missing

No `magpie_*` tools means the Magpie connector isn't connected. In Claude Code, run `/mcp` and sign in to `magpie`. In Claude, connect Magpie Signal under Settings, Connectors. In OpenClaw, run `openclaw mcp add magpie --url https://api.magpiesignal.com/mcp --transport streamable-http --auth oauth`, then `openclaw mcp login magpie`. Accounts start at https://magpiesignal.com with a free trial.
