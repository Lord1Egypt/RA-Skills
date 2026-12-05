# webtoon-reading-discovery — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**6 endpoints across 1 platform group(s).**

## WEBTOON (6)

### `webtoon_canvas`

- **HTTP:** `GET /webtoon/canvas`
- **What:** Browse WEBTOON Canvas series by genre tab. Returns one page of WEBTOON's (webtoons.com) Canvas catalogue, the user-published side of the site, for one genre tab and sort order: twenty series per page, each with its title number, title, genre label, creator name, the site's like counter, subscriber badge, COMPLETED/ON HIATUS status, thumbnail and URL. genre_tab is the site's own 26-value tab set (ALL plus 25 genres). A page past the end is served as the last page; page reports the page actually served and has_next_page reads the site's own paginator. Pass a title_no with type=canvas to webtoon-series for episodes.
- **Params:** `genre_tab` (string, optional) — Canvas genre tab, defaults to ALL; `language` (string, optional) — Catalogue language, defaults to en; `page` (integer, optional) — 1-based page, twenty series per page; defaults to 1; `sort` (string, optional) — Result ordering, defaults to MANA

### `webtoon_episodes_feed`

- **HTTP:** `GET /webtoon/episodes-feed`
- **What:** Get a WEBTOON series' newest episodes from its RSS feed. Returns a WEBTOON (webtoons.com) Originals series' RSS feed as metadata: the series title, description, URL, image and last build time, plus the newest twenty episodes with episode number, title, viewer URL, exact publication time and byline. The feed's panel images are never returned. Works for a title in any catalogue language. Only Originals publish a feed, and Canvas title numbers are a separate namespace, so pass an Originals title number; an unknown one is a 404. Costs two upstream reads: the series page to find the canonical feed path, then the feed.
- **Params:** `title_no` (integer, **required**) — WEBTOON Originals title number

### `webtoon_locales`

- **HTTP:** `GET /webtoon/locales`
- **What:** List WEBTOON's catalogue languages. Returns the WEBTOON (webtoons.com) catalogue languages from the site's own hreflang links: each locale's language code (pass it as the language parameter of webtoon-genres, webtoon-genre, webtoon-originals, webtoon-rankings, webtoon-search, webtoon-canvas and webtoon-creator), its hreflang value and home URL, and whether the API supports it. Each language is a separate catalogue with its own titles, schedule, charts and genre set.
- **Params:** _none_

### `webtoon_originals`

- **HTTP:** `GET /webtoon/originals`
- **What:** List one day of WEBTOON's release calendar. Returns one day of WEBTOON's (webtoons.com) Originals release calendar: every series updating that day, with each series' title number, title, genre, authors, thumbnail, canonical URL, the site's own counter and the UP badge. The complete day is one document, so there is no paging. Use the complete tab for finished series.
- **Params:** `day` (string, **required**) — Release day tab; `language` (string, optional) — Catalogue language, defaults to en; `sort` (string, optional) — Result ordering

### `webtoon_search`

- **HTTP:** `GET /webtoon/search`
- **What:** Search WEBTOON series by keyword. Returns one page of WEBTOON (webtoons.com) search results, grouped into the page's own ORIGINALS and CANVAS sections. Each card carries its title number, title, authors, genre path segment, absolute URL, thumbnail, WEBTOON's own view counter, UP badge, adult flag and normalized webtoon_type; pass a card's title_no to webtoon-series for episode metadata. scope selects the site's own tab: all (the default) is a combined preview of at most 12 cards per section and cannot be paged, while originals and canvas serve up to 30 cards per page and return an empty sections list for a page past the end. A keyword that matches nothing is a valid 200 with no sections. Search cards carry no genre label, so genre is the hyphenated path segment from the card's own href (map it through webtoon-genres for webtoon-genre) and is empty for canvas cards.
- **Params:** `keyword` (string, **required**) — Keyword to search series titles and creators for; `language` (string, optional) — Catalogue language, defaults to en; `page` (integer, optional) — 1-based results page; page above 1 requires scope=originals or scope=canvas; `scope` (string, optional) — Search scope: the site's own ALL, ORIGINALS or CANVAS tab

### `webtoon_series`

- **HTTP:** `GET /webtoon/series`
- **What:** Get a WEBTOON series with a page of its episode list. Returns one WEBTOON (webtoons.com) series: title, genre, authors, summary, cover, the site's own view and subscribe counters, the release-day line, and a ten-episode page window (episode number, title, release date, thumbnail, viewer URL, UP badge). Take title_no from any listing endpoint's card. The page window is fixed at ten episodes; episode_count is the page's own total ("86 Episodes") with total_pages, and has_next_page reads the page's paginator. sort=oldest lists from episode 1. page reports the page actually served: a page past the end is served as the last page. The response also carries the paywall note, first-episode link, keywords, square cover, the credited roles from the author-info panel with their social links, the creators' other works and the "You may also like" rail. An unknown title number is a 404. Pass type=canvas for a Canvas title number (a separate namespace); the response reports the title's catalogue language and type, each episode's like counter, and the creators whose bylines link to a community profile. Panel images and Fast Pass state are never returned.
- **Params:** `page` (integer, optional) — 1-based episode page, ten episodes per page; defaults to 1; `sort` (string, optional) — Episode order: newest (default, newest first) or oldest (from episode 1); page numbers count in that order; `title_no` (integer, **required**) — WEBTOON title number from any listing card; `type` (string, optional) — Series type, defaults to originals; Canvas title numbers are a separate namespace
