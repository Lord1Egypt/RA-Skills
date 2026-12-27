---
name: search-trends
description: Looks up US search trends with Next Big. Use when someone asks whether a search, product, niche or topic is rising, cooling or fading, wants the rising or fading searches in a category, wants searches compared, or is choosing what to sell, build or write about and needs demand figures.
compatibility: Needs network access and the Next Big MCP server at https://app.nextbig.io/mcp (no login).
metadata:
  version: "1.0.0"
---

# Search trends with Next Big

Next Big publishes pages on US searches and whether they are rising, cooling or fading. Its six tools read those pages and change nothing.

## Pick the tool

| The question | Tool |
|---|---|
| "Is X still growing?" One search | `get_trend` |
| "What's rising in beauty?" | `list_rising_trends`, with `category` |
| "What's fading?" | `list_fading_trends`, with `category` when one is named |
| "X or Y?" Two to five searches | `compare_trends` |
| A topic, when the exact search isn't known | `search_trends` |
| "Which categories do you cover?" | `list_categories` |

If the tools are missing, the server isn't connected. Its address is `https://app.nextbig.io/mcp` (Streamable HTTP, no login). Tell the user how to add it instead of answering from memory.

## Read the answer

- **Change**: each window (3 months, 1 year, 2 years) gives the level at both ends. The level is an index of interest, not a number of searches. Windows differ in what they average, so quote the dates given.
- **`within_noise: true`**: the change is no bigger than the search's usual ups and downs. Call it flat, whatever the percentage says.
- **`three_months_season_removed`**: the 3-month change without its usual season. When it is far below the plain figure, say the rise is mostly seasonal. When it is null, a season may still be part of the rise.
- **`confirmed_by_next_big_pulse`**: say which trends are confirmed and which aren't.
- **`verdict`**: its `meaning` says it in plain words. Use those words.
- **`searches_a_month_us`**: an estimate. Give the range as well as the middle.
- **`about`, `meaning`, `caution`**: read them before describing the search. A word can have several meanings, and the page follows one.

## Answer well

1. Lead with the answer: rising, flat, cooling or fading, over which window.
2. Give the figure with its dates and the date of the data.
3. Link each search to its page with the `url` returned.
4. Lists put confirmed trends first. If you sort them another way, say so.
5. A large percentage from a tiny starting level is a small change. Say so when the first value is close to zero.

## When there is no page

`get_trend` returns `found: false` with the closest searches. That means Next Big hasn't published a page. It doesn't mean the search isn't rising. Offer the closest ones and don't fill the gap with a guess.

## Don't

- Present estimates as counts, or a projection as a fact.
- Use the figures as financial or medical advice.
- Extend them beyond the US, or beyond searches Next Big has a page for.
