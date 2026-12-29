# news-briefing-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Endpoints this skill uses, grouped by platform. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**28 endpoints across 5 platform group(s).**

## GDELT (8)

### `gdelt_context`

- **HTTP:** `GET /gdelt/context`
- **What:** Sentence-level co-occurrence search across recent GDELT coverage. Searches the last 72 hours of GDELT-monitored news for sentences where every term of the required `query` appears together. Returns up to `maxrecords` rows (default 75, max 200), each with the matching sentence, its surrounding context, title, URL, domain, language and an `is_quote` flag. Filter with `domain`, `language`, `is_quote`, `timespan` or `from` and `to`, and order with `sort`.
- **Params:** `domain` (string, optional) — Convenience domain filter, appended to the query as domain:VALUE.; `from` (string, optional) — Start of an absolute time window. Accepts YYYY-MM-DD, RFC3339, or GDELT's raw YYYYMMDDHHMMSS. Cannot be combined with timespan; GDELT caps this endpoint's window at 72 hours.; `is_quote` (boolean, optional) — Only return sentences GDELT identified as a quotation.; `language` (string, optional) — Source-language filter (GDELT's searchlang parameter). Space-segmented languages only (excludes CJK and similar).; `maxrecords` (integer, optional) — Rows to return. GDELT's own hard cap is 200 for this endpoint (lower than gdelt-search's 250); there is no pagination cursor beyond it.; `query` (string, **required**) — GDELT query string. All terms must co-occur in the same sentence. Supports quoted phrases, (a OR b), domain:example.com.; `sort` (string, optional) — Result order.; `timespan` (string, optional) — Relative time window ending now, e.g. 30min, 6h, 3d. Cannot be combined with from/to. GDELT caps this endpoint's window at 72 hours.; `to` (string, optional) — End of an absolute time window. Same formats as from.

### `gdelt_search`

- **HTTP:** `GET /gdelt/search`
- **What:** Search global news coverage indexed by GDELT. Searches global news coverage indexed by GDELT for the required `query`, which accepts quoted phrases, `(a OR b)`, `theme:`, `tone<N` and `domain:`. Narrow with `country`, `language`, `domain`, and `timespan` or `from` and `to` (about the last 3 months are indexed). Returns up to `maxrecords` articles (default 75, max 250) with title, URL, domain, language, source country and `seen_at`.
- **Params:** `country` (string, optional) — Convenience source-country filter, appended to the query as sourcecountry:VALUE. Accepts a GDELT-recognized country name (no spaces) or 2-letter FIPS code.; `domain` (string, optional) — Convenience domain filter, appended to the query as domain:VALUE.; `from` (string, optional) — Start of an absolute time window. Accepts YYYY-MM-DD, RFC3339, or GDELT's raw YYYYMMDDHHMMSS. Cannot be combined with timespan; GDELT only indexes roughly the last 3 months.; `language` (string, optional) — Convenience source-language filter, appended to the query as sourcelang:VALUE. Accepts a GDELT-recognized language name or 3-letter code.; `maxrecords` (integer, optional) — Rows to return. GDELT's own hard cap is 250; there is no pagination cursor beyond it.; `query` (string, **required**) — GDELT query string. Supports GDELT's own search operators: quoted phrases, (a OR b), theme:NAME, tone<N / tone>N, near20:\; `sort` (string, optional) — Result order.; `timespan` (string, optional) — Relative time window ending now, e.g. 1h, 2d, 1w, 3m. Cannot be combined with from/to.; `to` (string, optional) — End of an absolute time window. Same formats as from.

### `gdelt_timeline`

- **HTTP:** `GET /gdelt/timeline`
- **What:** Coverage volume or tone over time for a GDELT query. Returns how coverage of the required GDELT `query` changes over time, as dated points. `metric` picks `volume` (the default, share of monitored articles), `volume_raw` (matching article count), `tone` (average sentiment), or `lang` and `country` for one series per language or country. Filter with `country`, `language`, `domain`, `timespan` or `from` and `to`; `smooth` runs 0 to 30 (default 0).
- **Params:** `country` (string, optional) — Convenience source-country filter, appended to the query as sourcecountry:VALUE.; `domain` (string, optional) — Convenience domain filter, appended to the query as domain:VALUE.; `from` (string, optional) — Start of an absolute time window. Accepts YYYY-MM-DD, RFC3339, or GDELT's raw YYYYMMDDHHMMSS. Cannot be combined with timespan.; `language` (string, optional) — Convenience source-language filter, appended to the query as sourcelang:VALUE.; `metric` (string, optional) — Timeline metric. lang and country return one series per language/country instead of one aggregate series.; `query` (string, **required**) — GDELT query string. Same syntax as gdelt-search's query.; `smooth` (integer, optional) — Moving-window smoothing applied to the timeline, in steps. 0 disables smoothing.; `timespan` (string, optional) — Relative time window ending now, e.g. 1h, 2d, 1w, 3m. Cannot be combined with from/to.; `to` (string, optional) — End of an absolute time window. Same formats as from.

### `gdelt_tonechart`

- **HTTP:** `GET /gdelt/tonechart`
- **What:** Sentiment histogram for a GDELT query. Returns a sentiment histogram for the required GDELT `query`: one bin per integer tone value, each with an article `count` and a short sample of top articles with title and URL. Filter with `country`, `language`, `domain`, and `timespan` or `from` and `to`. A tone value with no matching articles is absent rather than returned with a zero count.
- **Params:** `country` (string, optional) — Convenience source-country filter, appended to the query as sourcecountry:VALUE.; `domain` (string, optional) — Convenience domain filter, appended to the query as domain:VALUE.; `from` (string, optional) — Start of an absolute time window. Accepts YYYY-MM-DD, RFC3339, or GDELT's raw YYYYMMDDHHMMSS. Cannot be combined with timespan.; `language` (string, optional) — Convenience source-language filter, appended to the query as sourcelang:VALUE.; `query` (string, **required**) — GDELT query string. Same syntax as gdelt-search's query.; `timespan` (string, optional) — Relative time window ending now, e.g. 1h, 2d, 1w, 3m. Cannot be combined with from/to.; `to` (string, optional) — End of an absolute time window. Same formats as from.

### `gdelt_tv_search`

- **HTTP:** `GET /gdelt/tv-search`
- **What:** Search television news coverage (spoken transcript or on-screen text). Searches one required `station` in GDELT's TV News Explorer, an index of the Internet Archive's television news archive. Match on `transcript` or `caption` (the spoken words) or on `onscreen_text`, with `exclude_` options, and limit by `timespan` or `from` and `to`. Returns up to `maxrecords` clips (default 50, max 1000), newest first, with show, station, times, the matched text, clip URL and thumbnail.
- **Params:** `caption` (array, optional) — Same search as transcript: GDELT keeps one spoken transcript per station, from broadcaster captions or speech-to-text. Repeatable; values are OR'd together, and AND'd with transcript.; `exclude_caption` (array, optional) — Same as exclude_transcript.; `exclude_onscreen_text` (array, optional) — Leave out matches whose on-screen text contains this value. Repeatable; every value must be absent. Use with onscreen_text.; `exclude_transcript` (array, optional) — Leave out matches whose spoken text contains this value. Repeatable; every value must be absent.; `from` (string, optional) — Start of an absolute time window, UTC. Accepts YYYY-MM-DD, RFC3339, or YYYYMMDDHHMMSS. Cannot be combined with timespan.; `maxrecords` (integer, optional) — Rows to return. There is no pagination cursor; page back with to.; `onscreen_text` (array, optional) — Words or a phrase of up to 5 words in the text shown on screen. Repeatable; values are OR'd together. Cannot be combined with transcript or caption.; `sort` (string, optional) — Result order. Only datedesc (newest first) is available.; `station` (string, **required**) — Station id, e.g. `CNN`, `MSNBC`, `FOXNEWS`, `BBCNEWS` or `KGO`. gdelt-tv-stationdetails lists every valid id.; `timespan` (string, optional) — Relative time window ending now, e.g. 1h, 7d, 3m, 1y. Cannot be combined with from/to. Omit both for the most recent clips.; `to` (string, optional) — End of an absolute time window. Same formats as from.; `transcript` (array, optional) — Words or a phrase of up to 5 words in the spoken transcript. Repeatable; values are OR'd together. At least one of transcript, caption or onscreen_text is required.

### `gdelt_tv_stationchart`

- **HTTP:** `GET /gdelt/tv-stationchart`
- **What:** Compare how often television stations mentioned a topic. Compares how many times each requested television station mentioned a topic, from GDELT's TV News Explorer. At least one `station` is required, up to 6. Match on `transcript` or `caption` (the spoken words) or on `onscreen_text`, with `exclude_` options, and limit by `timespan` or `from` and `to`. Returns each station with a `count`. The source counts at most 5,000 spoken or 50,000 on-screen matches per station; `capped` marks a station that reached it, so use a window short enough that none is capped before comparing.
- **Params:** `caption` (array, optional) — Same search as transcript: GDELT keeps one spoken transcript per station, from broadcaster captions or speech-to-text. Repeatable; values are OR'd together, and AND'd with transcript.; `exclude_caption` (array, optional) — Same as exclude_transcript.; `exclude_onscreen_text` (array, optional) — Leave out matches whose on-screen text contains this value. Repeatable; every value must be absent. Use with onscreen_text.; `exclude_transcript` (array, optional) — Leave out matches whose spoken text contains this value. Repeatable; every value must be absent.; `from` (string, optional) — Start of an absolute time window, UTC. Accepts YYYY-MM-DD, RFC3339, or YYYYMMDDHHMMSS. Cannot be combined with timespan.; `onscreen_text` (array, optional) — Words or a phrase of up to 5 words in the text shown on screen. Repeatable; values are OR'd together. Cannot be combined with transcript or caption.; `station` (array, **required**) — Repeatable, up to 6 stations to compare. Station id, e.g. `CNN`, `MSNBC`, `FOXNEWS`, `BBCNEWS` or `KGO`. gdelt-tv-stationdetails lists every valid id.; `timespan` (string, optional) — Relative time window ending now, e.g. 1h, 7d, 3m, 1y. Cannot be combined with from/to. Omit both for the most recent matches, up to the source limit per station.; `to` (string, optional) — End of an absolute time window. Same formats as from.; `transcript` (array, optional) — Words or a phrase of up to 5 words in the spoken transcript. Repeatable; values are OR'd together. At least one of transcript, caption or onscreen_text is required.

### `gdelt_tv_stationdetails`

- **HTTP:** `GET /gdelt/tv-stationdetails`
- **What:** List the television stations GDELT can search. Lists the television stations in GDELT's TV News Explorer, worldwide, each with its `id`, `label`, country, and first and last archived day. Use the ids as `station` in the GDELT TV endpoints. `match_channel` picks the list for spoken-transcript search (default) or for on-screen text search, which covers fewer stations.
- **Params:** `match_channel` (string, optional) — Which search the stations are listed for. transcript also covers caption.

### `gdelt_tv_timeline`

- **HTTP:** `GET /gdelt/tv-timeline`
- **What:** Daily mention count for a topic on one television station. Returns how many times a topic was mentioned per UTC day on one required `station`, from GDELT's TV News Explorer. Match on `transcript` or `caption` (the spoken words) or on `onscreen_text`, with `exclude_` options, and limit by `timespan` or `from` and `to`. The source counts the most recent 5,000 spoken or 50,000 on-screen matches; when a query has more, `capped` is true and `cutoff_day` is the oldest day counted.
- **Params:** `caption` (array, optional) — Same search as transcript: GDELT keeps one spoken transcript per station, from broadcaster captions or speech-to-text. Repeatable; values are OR'd together, and AND'd with transcript.; `exclude_caption` (array, optional) — Same as exclude_transcript.; `exclude_onscreen_text` (array, optional) — Leave out matches whose on-screen text contains this value. Repeatable; every value must be absent. Use with onscreen_text.; `exclude_transcript` (array, optional) — Leave out matches whose spoken text contains this value. Repeatable; every value must be absent.; `from` (string, optional) — Start of an absolute time window, UTC. Accepts YYYY-MM-DD, RFC3339, or YYYYMMDDHHMMSS. Cannot be combined with timespan.; `onscreen_text` (array, optional) — Words or a phrase of up to 5 words in the text shown on screen. Repeatable; values are OR'd together. Cannot be combined with transcript or caption.; `station` (string, **required**) — Station id, e.g. `CNN`, `MSNBC`, `FOXNEWS`, `BBCNEWS` or `KGO`. gdelt-tv-stationdetails lists every valid id.; `timespan` (string, optional) — Relative time window ending now, e.g. 1h, 7d, 3m, 1y. Cannot be combined with from/to. Omit both for the most recent matches, up to the source limit per station.; `to` (string, optional) — End of an absolute time window. Same formats as from.; `transcript` (array, optional) — Words or a phrase of up to 5 words in the spoken transcript. Repeatable; values are OR'd together. At least one of transcript, caption or onscreen_text is required.

## BBC (5)

### `bbc_article`

- **HTTP:** `GET /bbc/article`
- **What:** Get BBC News article content. Returns a BBC News article's public metadata and body paragraphs from a canonical article URL. Live pages are not supported.
- **Params:** `url` (string, **required**) — Canonical BBC News article URL

### `bbc_author`

- **HTTP:** `GET /bbc/author`
- **What:** Get a BBC News correspondent's profile. Returns a BBC News correspondent's profile from `url`, a canonical `bbc.co.uk/news/correspondents/<slug>` address: name, short `bio` and recent articles with title, URL, section and publication date when the page shows one. `published_at` is `YYYY-MM-DD` when the page gives a full date; items labelled only with a relative time, such as `2 days ago`, come back as written.
- **Params:** `url` (string, **required**) — Canonical BBC News correspondent URL

### `bbc_headlines`

- **HTTP:** `GET /bbc/headlines`
- **What:** Get BBC News section headlines. Returns fresh BBC News headlines for one section, `world` by default. `section` can be `all`, `world`, `uk`, `politics`, `business`, `health`, `science_and_environment`, `technology` or `entertainment_and_arts`; `all` can mix stories from several sections. Each item has a title, URL, summary and publication time when available.
- **Params:** `section` (string, optional) — BBC News RSS section, defaults to world

### `bbc_live`

- **HTTP:** `GET /bbc/live`
- **What:** Get a BBC News live-page text snapshot. Returns the current server-rendered text updates from one canonical BBC News live URL. It does not subscribe to updates or return broadcast, player, or stream data.
- **Params:** `url` (string, **required**) — Canonical BBC News live URL

### `bbc_search`

- **HTTP:** `GET /bbc/search`
- **What:** Search public BBC pages. Returns a bounded page of public BBC search-result metadata: title, URL, standfirst summary, display date, and a type of article, video, audio, live, topic, or page. Topic items are BBC topic hub pages rather than articles and carry no published_at. Media entries link only to their BBC landing pages; the results page carries no streams, downloads or transcripts, so none exist to return.
- **Params:** `page` (integer, optional) — Results page, defaults to 1; `q` (string, **required**) — Search query, up to 120 characters

## CNN (4)

### `cnn_article`

- **HTTP:** `GET /cnn/article`
- **What:** CNN article content. Returns a CNN article's headline, description, author, publication and update times, section, image, and body paragraphs. Provide a canonical cnn.com article URL.
- **Params:** `url` (string, **required**) — Canonical cnn.com article URL

### `cnn_author`

- **HTTP:** `GET /cnn/author`
- **What:** CNN profile page. Returns one CNN profile's byline metadata (name and title), bio paragraphs, social accounts, and recent articles/videos. Provide either a profile slug or a canonical cnn.com/profiles/<slug> URL.
- **Params:** `slug` (string, optional) — CNN profile slug, e.g. jake-tapper-profile (a slug without the -profile suffix is tried with it first, then as-is); `url` (string, optional) — Canonical cnn.com/profiles/<slug> URL, as an alternative to slug

### `cnn_headlines`

- **HTTP:** `GET /cnn/headlines`
- **What:** CNN section headlines. Returns the current CNN headline stream for one section, including title, article URL, description, publication time, and image when available.
- **Params:** `section` (string, optional) — CNN section. Allowed values: world, us, politics, business, health, entertainment, style, travel, sports, science, climate, weather, opinion. Default world.

### `cnn_live_story`

- **HTTP:** `GET /cnn/live-story`
- **What:** CNN live story updates. Returns a CNN live story from its canonical cnn.com live-news `url`: title, description, last update time and the posts in chronological order. Each post has an id, title, paragraphs of text, and published and updated times.
- **Params:** `url` (string, **required**) — Canonical cnn.com live-news URL

## Guardian (4)

### `guardian_article`

- **HTTP:** `GET /guardian/article`
- **What:** Get Guardian article content. Returns a Guardian article by `url`, a canonical `www.theguardian.com` article link. The response has the title, description, section, authors, lead image, publication and update times, and the body as `paragraphs`. Live-blog timelines are not supported.
- **Params:** `url` (string, **required**) — Canonical www.theguardian.com article URL

### `guardian_author`

- **HTTP:** `GET /guardian/author`
- **What:** Get Guardian contributor profile. Returns one Guardian contributor's public profile: name, bio, Twitter handle, byline image, and one page of their recent articles. Provide either the contributor's profile slug or the full profile page URL.
- **Params:** `page` (integer, optional) — 1-based article-history page, 1 to 100, defaults to 1; `slug` (string, optional) — Guardian contributor profile slug, e.g. hannah-devlin; `url` (string, optional) — Canonical https://www.theguardian.com/profile/<slug> page URL, as an alternative to slug

### `guardian_headlines`

- **HTTP:** `GET /guardian/headlines`
- **What:** Get Guardian section headlines. Returns recent Guardian headlines for one section. `section` is optional and defaults to `world`; the other values are `uk-news`, `us-news`, `politics`, `business`, `technology`, `environment`, `science`, `sport`, `culture`, `lifeandstyle` and `commentisfree`. Each item has a title, URL, summary, publication time and author, plus its section when available.
- **Params:** `section` (string, optional) — Guardian RSS section, defaults to world

### `guardian_topic`

- **HTTP:** `GET /guardian/topic`
- **What:** Get Guardian topic archive. Returns the stories on a public Guardian tag archive (20 per page, newest first, with total pages and results) or section front (a single curated page, is_front true). topic is a Guardian tag or section slug and page defaults to 1. resolved_topic reports the path actually served, which differs for edition-scoped fronts.
- **Params:** `page` (integer, optional) — 1-based archive page, 1 to 100, defaults to 1; `topic` (string, **required**) — Guardian tag or section slug

## Yahoo News (7)

### `yahoo_news_article`

- **HTTP:** `GET /yahoo-news/article`
- **What:** Yahoo News article content. Returns a single Yahoo News article's full content: headline, description, author, publish/update time, section, image, keywords, original publisher, and body paragraphs. Accepts a canonical yahoo.com/news article URL, such as one returned by the home or category story streams.
- **Params:** `url` (string, **required**) — Canonical www.yahoo.com/news article URL

### `yahoo_news_category`

- **HTTP:** `GET /yahoo-news/category`
- **What:** Yahoo News section story stream. Returns a Yahoo News section's story stream: title, destination URL, summary, source, publish time, comment count, and thumbnail images for each story. Sourced from Yahoo News's own server-rendered section pages.
- **Params:** `category` (string, **required**) — Yahoo News section

### `yahoo_news_comment_replies`

- **HTTP:** `GET /yahoo-news/comments/replies`
- **What:** Yahoo News comment replies. Returns a page of a comment's replies: author, body, reaction counts, and pin status, with sort order and cursor-based pagination. Sourced from Yahoo's own comment platform gateway.
- **Params:** `comment_id` (string, **required**) — Parent comment id (the id field returned by /yahoo-news/comments); `content_id` (string, **required**) — Article id (the id field returned by home/category/article); `count` (integer, optional) — Number of replies to return, default 10, clamped to 1..50; `cursor` (string, optional) — Pagination cursor from a previous response's next_cursor; `sort` (string, optional) — Sort order, defaults to newest

### `yahoo_news_comments`

- **HTTP:** `GET /yahoo-news/comments`
- **What:** Yahoo News article comments. Returns a page of an article's top-level comments: author, body, reaction counts, reply count, and pin status, with sort order and cursor-based pagination. Sourced from Yahoo's own comment platform gateway.
- **Params:** `content_id` (string, **required**) — Article id (the id field returned by home/category/article); `count` (integer, optional) — Number of comments to return, default 10, clamped to 1..50; `cursor` (string, optional) — Pagination cursor from a previous response's next_cursor; `sort` (string, optional) — Sort order, defaults to top

### `yahoo_news_home`

- **HTTP:** `GET /yahoo-news/home`
- **What:** Yahoo News homepage story stream. Returns Yahoo News's homepage "need to know" story stream: title, destination URL, summary, source, publish time, comment count, and thumbnail images for each story. Sourced from Yahoo News's own server-rendered homepage.
- **Params:** _none_

### `yahoo_news_related`

- **HTTP:** `GET /yahoo-news/related`
- **What:** Yahoo News related articles. Returns a page of articles Yahoo recommends alongside a given article -- the "you may also like" strip at the bottom of an article page -- with cursor-based pagination. Sourced from Yahoo's own recommendation gateway.
- **Params:** `content_id` (string, **required**) — Article id (the id field returned by home/category/article); `count` (integer, optional) — Number of related articles to return, default 10, clamped to 1..50; `cursor` (string, optional) — Pagination cursor from a previous response's next_cursor

### `yahoo_news_suggest`

- **HTTP:** `GET /yahoo-news/suggest`
- **What:** Yahoo News search autocomplete suggestions. Returns Yahoo News search-box autocomplete suggestions for the required partial query `q`, as a flat list of suggested news search terms in `suggestions`. `count` sets how many (default 10, clamped to 1 to 20). A query with no matches returns an empty array, not an error. The response also has `query` and `fetched_at`.
- **Params:** `count` (integer, optional) — Number of suggestions to return, default 10, clamped to 1..20; `q` (string, **required**) — Partial search query to autocomplete
