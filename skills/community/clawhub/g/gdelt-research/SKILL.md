---
name: gdelt-research
description: Researches global news and television news coverage via the Crawlora API — GDELT web-news search/context/timeline/sentiment, plus GDELT's TV News Explorer index of speech and on-screen text from US and international TV news stations — returning clean JSON. Use when the user wants coverage-volume or sentiment trends over time, cross-outlet news search, sentence-level co-occurrence search, or what TV news said or showed on screen about a topic — OSINT, media-monitoring, and political/social-science research.
---

# News & TV coverage research (GDELT)

Search and chart global news coverage and television news via the GDELT
Project's own indexes — full-text search, sentence-level context search,
coverage/tone timelines, and (for TV) spoken words and on-screen text — all
as normalized JSON from the Crawlora API, no scraping.

## When to use this skill

- "What's the recent news coverage of X?" / "Search global news for X."
- "How has coverage of X trended over time?" / "Is coverage of X positive
  or negative?" (timeline + tone/sentiment).
- "What sentences mention X near Y?" (sentence-level co-occurrence, last 72
  hours only).
- "What did TV news say or show on screen about X?" (speech and on-screen
  text).
- "Which of these TV stations mentioned X the most?" (comparison of up to 6
  stations).
- OSINT, media-monitoring, or political/social-science research needing a
  free, no-auth global news/TV corpus.

## Setup (one-time)

- Get a free Crawlora API key (2,000 credits/mo, no card) at [https://crawlora.net](https://crawlora.net?utm_source=github&utm_medium=referral&utm_campaign=crawlora-skills).
- Set `CRAWLORA_API_KEY` in the environment before running the helper.
- The helper reads `CRAWLORA_API_KEY` from the environment and sends requests to `https://api.crawlora.net/api/v1`. Missing/invalid key → `401`.

## How it works

**Web news:**

1. **Search** — `/gdelt/search` (`query`, required; optional `country`,
   `domain`, `language`, `from`/`to`/`timespan`, `sort`, `maxrecords`)
   searches GDELT's continuously updated global news index.
2. **Context** — `/gdelt/context` (`query`, required; `is_quote` to scope
   to quoted text) does sentence-level co-occurrence search — **last 72
   hours of coverage only**.
3. **Timeline** — `/gdelt/timeline` (`query`, `metric` for volume vs. tone,
   `smooth`) returns how coverage volume or tone has trended over time.
4. **Tone chart** — `/gdelt/tonechart` (`query`) returns a sentiment
   histogram for a query's matching coverage.

**Television (GDELT TV News Explorer):**

5. **Stations** — `/gdelt/tv-stationdetails` lists the station ids to use as
   `station`, with country and archive dates. Pass
   `match_channel=onscreen_text` for the smaller list of stations with
   searchable on-screen text.
6. **Search** — `/gdelt/tv-search` (`station` and one positive text filter,
   both required) returns matching clips, newest first. Filter with `caption`
   or `transcript` (both search the same spoken text), or with
   `onscreen_text`, and drop matches with the `exclude_*` counterparts.
7. **Timeline** — `/gdelt/tv-timeline` returns the number of matches per day
   for one station.
8. **Station comparison** — `/gdelt/tv-stationchart` returns each station's
   match count for 1 to 6 stations (repeat `station`).

Full endpoint list, methods, and params: [`reference/endpoints.md`](reference/endpoints.md).

## Calling the API

```sh
# Global news search:
scripts/crawlora.sh /gdelt/search query="semiconductor export controls" | jq '.'

# Coverage volume trend over time:
scripts/crawlora.sh /gdelt/timeline query="semiconductor export controls" metric=timelinevol | jq '.'

# Sentiment histogram:
scripts/crawlora.sh /gdelt/tonechart query="semiconductor export controls" | jq '.'

# TV: search what one station said:
scripts/crawlora.sh /gdelt/tv-search station=CNN caption="export controls" timespan=30d | jq '.'

# TV: current station list:
scripts/crawlora.sh /gdelt/tv-stationdetails | jq '.'
```

Use `scripts/crawlora.sh` for all requests; it keeps the API key out of command-line arguments.


## Endpoint reference

See [`reference/endpoints.md`](reference/endpoints.md) for every GDELT
web-news and TV endpoint this skill uses.

## Examples

- **Media narrative tracking:** `/gdelt/timeline` (volume) +
  `/gdelt/tonechart` (sentiment) for the same query to see both how much
  and how favorably a topic is covered over time.
- **Cross-medium check:** the same query through `/gdelt/search` (web news)
  and `/gdelt/tv-search` (TV) to compare print/online vs. broadcast
  framing.
- **Breaking-story monitoring:** `/gdelt/context` for sentence-level
  co-occurrence in the last 72 hours — catches emerging framing before a
  full-timeline trend is visible.
- **TV station comparison:** `/gdelt/tv-stationchart` to see which of the
  chosen stations mentioned a topic most, then `/gdelt/tv-search` to read
  the clips behind the counts.

## Notes & limits

- **Credits / pay-on-success:** billed only on `2xx`; free tier 2,000 credits/mo.
  Key at [https://crawlora.net](https://crawlora.net?utm_source=github&utm_medium=referral&utm_campaign=crawlora-skills).
- **Public data only** — GDELT's own public indexes; no authentication
  possible or needed upstream.
- **Security:** key lives in `CRAWLORA_API_KEY` only — never hardcode, query-param, or commit it.
- **`/gdelt/context` only covers the last 72 hours** — use `/gdelt/search`
  or the timeline/tone endpoints for anything further back.
- **TV search, timeline and station comparison require `station`** — list
  valid values via `/gdelt/tv-stationdetails` first if unsure.
- **Speech and on-screen text are separate TV indexes.** Query them in
  separate calls; `onscreen_text` cannot be combined with `caption` or
  `transcript`.
- **TV results are limited to matching text.** There are no show, weekday,
  topic-entity or image-label filters. A search returns at most 1,000 clips,
  so narrow the dates for a busy topic.
- **TV counts are matches, not airtime.** When `capped` is true, days before
  `cutoff_day` are missing, so the total is a minimum. Shorten the window
  before comparing stations.
- `timespan` and `from`/`to` are alternative ways to scope a date range —
  don't mix them; pick one.
