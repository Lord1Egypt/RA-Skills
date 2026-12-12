---
name: competitor-brief
description: Use when the user asks what competitors did this week or recently, wants a weekly or daily competitor summary, a client update for an ecommerce brand, or a team brief on competitor prices, sales, emails and ads.
---

# Competitor brief

## Steps

1. Call `magpie_week_brief`. Pass `days` when the user names a period (1 to 31); it covers 7 days otherwise.
2. If the account tracks no stores yet, say so and offer the `check-a-store` skill for any competitor's domain.

## Brief

Write it in this order, and leave out any section with nothing in it:

1. **Headline**: the one change that matters most this period, in one sentence.
2. **Sales**: started, running and ended, each with store, date, share of range and depth.
3. **Prices**: regular prices raised and lowered, with the products and amounts.
4. **Banners and offers**: new banner wording, codes, free-shipping thresholds.
5. **Emails and ads**: what each store sent or started running, and the offer in it.
6. **No change**: the stores where nothing happened, in one line.
7. **Worth doing**: up to three actions the user could take, each tied to a change above.

Every date and figure comes from the tool result. For a client update, write it so it can be pasted into an email unchanged.

## When the tools are missing

No `magpie_*` tools means the Magpie connector isn't connected. In Claude Code, run `/mcp` and sign in to `magpie`. In Claude, connect Magpie Signal under Settings, Connectors. In OpenClaw, run `openclaw mcp add magpie --url https://api.magpiesignal.com/mcp --transport streamable-http --auth oauth`, then `openclaw mcp login magpie`. Accounts start at https://magpiesignal.com with a free trial.
