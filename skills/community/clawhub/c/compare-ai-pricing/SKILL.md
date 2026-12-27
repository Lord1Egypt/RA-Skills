---
name: compare-ai-pricing
description: Look up and compare current prices of AI subscriptions (Claude, ChatGPT, Gemini, Grok, Kimi, GLM and others) and pay-as-you-go model APIs, and estimate the monthly cost of a token volume. Use when the user asks what an AI plan or model API costs, which plans include a model or fit a budget, which API is cheapest, or whether an API or a subscription is cheaper for their usage. Not for deciding what to charge for the user's own product.
compatibility: Needs network access, through either the Tooloy MCP server or an HTTP client such as curl.
metadata:
  author: Tooloy
  version: "0.1.2"
---

# Compare AI pricing

AI prices and model line-ups change often, so do not answer from memory. Get them from [Tooloy](https://tooloy.com)'s free, read-only service. It needs no account or API key.

## Call the service

If the tools `compare_ai_pricing` and `estimate_ai_cost` are available from a Tooloy MCP server, use them. Otherwise send the same call over HTTP:

```bash
curl -sS https://tooloy.com/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"compare_ai_pricing","arguments":{"model":"claude opus","billing":"usage"}}}'
```

The reply is one `data:` line. The result is JSON text in `result.content[0].text`. If `error` or `result.isError` is present, read its message, correct the arguments and retry once.

Send only the filters and token counts below. Never send the user's prompts, code, files or credentials.

## Choose the tool

**`compare_ai_pricing`**: what something costs, which plans include a model, what fits a budget. All arguments are optional.

| Argument | Meaning |
| --- | --- |
| `model` | Words of the model name, such as `claude opus` or `gpt-6` |
| `provider` | Company that sells the plan or API, or develops the model |
| `billing` | `subscription` or `usage` (pay-as-you-go API) |
| `max_monthly_fee` | Highest monthly fee in USD, inclusive. Returns subscriptions only |
| `sort_by` | `monthly_fee`, `input_price`, `output_price` or `blended_price`, lowest first |
| `limit`, `offset` | Page size (1–50, default 20) and rows to skip |

A subscription has one row per included model, so the same plan can appear several times. If `total` is larger than the rows returned, narrow the filters or read the next page before calling anything the cheapest.

**`estimate_ai_cost`**: what a monthly token volume costs, and whether a subscription would cover it.

| Argument | Meaning |
| --- | --- |
| `input_tokens` (required) | Uncached input tokens per month |
| `output_tokens` (required) | Output tokens per month, including reasoning |
| `cached_input_tokens` | Input tokens per month read from the prompt cache, not counted in `input_tokens` |
| `model`, `provider`, `limit` | Same filters as above; `limit` applies to each list |

If the user does not know their volume, ask for it, or state the volume you assume. Coding agents usually read far more cached tokens than fresh input, so ask about caching too.

If a filter finds nothing, the reply suggests names that exist. Try one of those before saying there is no data.

## Read the result

- Prices are US list prices in USD on monthly billing. API prices are per 1M tokens (`mtok`).
- A missing field means the value is not published or does not apply. Say it is unknown; do not fill it in.
- `price_tiers` holds other rates, such as long context. Mention them when the user's prompts are long enough to matter. `estimate_ai_cost` uses the base tier only.
- `estimated_monthly_tokens` is an estimate, never an official limit, and exists for few plans. Give its `estimate_confidence` with it.
- `workload_percent_of_allowance` is the share of the plan's estimated allowance the workload uses: 38 means it fits with 62% to spare, above 100 means it does not fit. `fit: "unknown"` means there is no estimate, not that the plan falls short.
- `blended_usd_per_mtok` assumes a cache-heavy workload. Use it to rank similar options, and use `estimate_ai_cost` for the user's real volume.

## Answer

1. Start with the direct answer: the price, the cheapest match or the better option.
2. Add a short table when comparing three or more options.
3. Give the official `source_url` and `checked_on` date for the prices you quote.
4. Say what the estimate leaves out if it could change the decision.
5. Link the full comparison once: [Tooloy AI pricing](https://tooloy.com/compare/ai-pricing).

If the service cannot be reached, say so and point to the vendor's pricing page. Do not present remembered prices as current.

To connect the MCP server instead of using HTTP, see the [setup guide](https://tooloy.com/docs/mcp).
