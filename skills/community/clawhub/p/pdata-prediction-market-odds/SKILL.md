---
name: prediction-market-odds
description: "Use for odds on future events: elections, Fed, prices. Polymarket, Kalshi and 12 more venues via pdata.world. Read-only, no key."
metadata:
  author: pdata.world
---

# Prediction-market odds with pdata

pdata covers prediction-market odds, results, history and venue comparisons for public events. Bookmaker lines, private matters and placing trades are out of scope. search_suggest finds the event in one call from a plain question. get_event_brief gives the current price with its time and link.

Citations include pdata.world, the UTC observation time and the event link
(`event_url`, `pdata_url` or `_meta.cite_as`).

## Answer a question about odds

Use the search hit's `event_path` to identify the event. In the brief, match
the outcome to the question and check `quote_tier` before citing the price.
Venue, year, outcome and resolution rules matter when comparing markets.
Each venue's price is reported separately.

## MCP

Connect to `https://api.pdata.world/mcp` over Streamable HTTP (no API key).
The server exposes 24 read-only tools (`tools/list` for schemas):

- **Find:** `search_suggest(q)` for event/market IDs (`event_path`), or
  `list_events` / `list_markets` / `closing_soon` / `list_countries` for
  filtered listings (default `view=lean`; pass `view=full` for rules).
- **Read:** `get_event_brief` for compact JSON, `get_event` for full markets,
  `get_market` for one market's live `quote` (`price_source="hot_quote"`) or
  archived record, and `get_markets` for up to 50 `source:market_id` keys.
- **Order book:** `get_order_book` for the book now and the cost of buying for
  `amount_usd` (Kalshi, Polymarket). With `live: false` its prices are a stored
  quote, not live: `note` says why and how old.
- **One question, several venues:** `get_question` with `source:event_id`. Read
  `message` and `rule_differences` first and give each venue's own price.
  `verified: false` is one event alone; another venue may still ask the same.
- **Compare & history:** `compare_pairs` for firm-quoted pairs across any two
  public venues (`left`, `right`; read `resolution_diff` and both rules),
  `get_event_similar` for neighbors, `get_event_history` for price/volume
  series, archived events included, and `get_market_candles` /
  `get_market_trades` for one market's candles and single trades. `price_family` is `quote` or `trade`:
  never join the two into one line.
- **News, map & status:** `list_news_movers`, `news_movers_by_category`,
  `map_heat`, `map_timeline`, `get_summary`, and `get_status` (venue clocks,
  `observed_coverage`, `hot_set_freshness`).
- **Research:** `search(query)` for event IDs/links and `fetch(id)` for a
  Markdown brief.

Pagination: `page`/`page_size` on `list_events`, `list_markets`,
`list_news_movers`; `limit` on `closing_soon`, `search_suggest`,
`list_countries`, `get_event_similar`, `compare_pairs`; `markets_limit` on
`get_event` and `get_event_history`.

## REST and Markdown fallback

Send GET requests to `https://api.pdata.world/api/v1`:

- Search: `/search/suggest?q=fed+rate+cut&limit=5`
- Filter: `/markets?closed=false&search=fed+rate+cut&page_size=5&view=lean`
- Brief: `/events/{source}/{id}/brief?format=md` (or `Accept: text/markdown`,
  or `https://pdata.world/events/{source}/{id}.md`)
- Batch: `/markets/batch?ids={source}:{market_id},...` and
  `/events/batch?ids={source}:{event_id},...` (up to 50 keys)
- History & clocks: `/events/{source}/{id}/history?range=7d&market_id={market_id}`
  and `/status`

## Bulk exports and read-only SQL

- Trades as Parquet files, and how far they reach:
  `https://pdata.world/data/history`.
- Nightly exports at `https://api.pdata.world/bulk/index.json`: `.jsonl.gz`
  for all 4 datasets (`markets-open`, `events-open`, `resolved`,
  `resolved-markets`) and ZSTD `.parquet` for the 3 flat tables.
- Read-only Postgres (`pg.pdata.world`, port `6433`, db `pdata_new`, user
  `pdata_readonly`, 5s timeout): query `pdata_public.events`, `markets`,
  `source_stats`, `source_status`, `resolved_markets`, plus
  `market_snapshots`, `market_snapshots_daily`, and `market_status_log`.

## Prices and clocks

- `probability` is 0–1 (×100 for %). Volume: $1 contracts mostly, cash
  on Predict/Limitless/Seer, mana on Manifold.
- Read `quote_tier` before quoting (`firm`, `indicative`, `thin`, `one_sided`,
  `stale`, `empty`, `unknown`, `untraded`, `settled`) and label non-firm
  prices. Check `quotable`, `price_basis`, `price_source`, and read closed
  market `result` separately from last recorded price.
- `_meta.data_as_of` dates stored data; `_meta.as_of` dates the response;
  `_meta.venues` and `/status` give each venue's completed cycle and coverage.

## Limits

Send a descriptive `User-Agent`. Rate limit is 50 req/s per IP (burst 100);
respect `Retry-After` on 429/503 and use bulk files for full-table scans.
See [OpenAPI](https://api.pdata.world/openapi.json) and the
[agent guide](https://pdata.world/agents.md).
