---
name: answer-competitor-sale
description: Use when a competitor online store has started a sale, discount, promo code or free-shipping offer and the user asks whether to match it, how to respond, or what it will cost them. Also for Black Friday, Cyber Monday and seasonal sale planning against a named competitor.
---

# Answer a competitor's sale

Magpie Signal records what each tracked competitor store does every day. Answer from those records, not from guesses about the competitor.

## Steps

1. Call `magpie_sale_response` with the competitor's name or domain. Leave `store` out if the user didn't name one; Magpie picks the likeliest.
2. If the competitor isn't tracked by the account, call `magpie_brand_offers` with its domain (1 credit) for its live banner, codes and recent sale periods.
3. If the user gives their own price and cost, or asks what matching would cost, call `magpie_promo_simulator` with `regularPrice`, `cogs` if known, and `competitorDomain`. Report any values it lists under `assumed` as assumptions.

## Answer

Write it in this order:

1. **What they did**: start date, share of the range on sale, average and deepest discount, banner wording, codes, and the emails and ads that went with it. Say how long this store's sales usually last.
2. **Options**: hold price, answer on a narrow set of products, or match. One line each on what it costs and when it makes sense.
3. **Recommendation**: one option, with the reason taken from the data above.
4. **Drafts**: a banner line, an email subject line and an ad headline for the recommended option.

Every date, percentage and price comes from a tool result. Where history is short, say so. Magpie is read-only: say that nothing was changed or sent.

## When the tools are missing or empty

- No `magpie_*` tools: the Magpie connector isn't connected. In Claude Code, run `/mcp` and sign in to `magpie`. In Claude, connect Magpie Signal under Settings, Connectors. In OpenClaw, run `openclaw mcp add magpie --url https://api.magpiesignal.com/mcp --transport streamable-http --auth oauth`, then `openclaw mcp login magpie`. Accounts start at https://magpiesignal.com with a free trial.
- No competitor sale running: say so and describe the most recent one instead.
