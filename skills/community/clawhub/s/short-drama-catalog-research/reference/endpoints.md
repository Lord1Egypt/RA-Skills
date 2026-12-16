# short-drama-catalog-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**6 endpoints across 2 platform group(s).**

## ReelShort (3)

### `reelshort_home`

- **HTTP:** `GET /reelshort/home`
- **What:** List ReelShort's home page shelves. Returns ReelShort's (reelshort.com) home page as ranked shelves of short dramas (New Release, TOP, Reel Original, Hidden Identity, and so on): shelf id and name, and for each title its id, title, description, cover, ReelShort link, episode count, tags, plays, favorites and the episode from which viewing is paid. Pass a shelf id to reelshort-shelf for the whole list. Only public catalog metadata is read. ReelShort's stream data (each title's `start_play` object with its encrypted `play_info` blob, chapter ids, durations and snapshots) is returned unfiltered in the record's `extras` object, in the upstream shape, together with every other field the typed record does not model.
- **Params:** `language` (string, optional) — Site locale, one of: en, es, pt, fr, de, it, ja, ko, th, id, tr, ar, ru, pl, ro, cs, bg, vi, zh-TW; defaults to en. Titles and tags are translated

### `reelshort_movie`

- **HTTP:** `GET /reelshort/movie`
- **What:** Get a ReelShort short drama and its episodes. Returns one ReelShort short drama: title, description, cover, link, language, episode count, plays, favorites, badge, dubbed and AI-generated flags, release times, tags with their kind (genre, style, mood, trope and more), cast with IMDb links, and the full episode list with each episode's id, number, link, likes, release time and whether it is free. Only public catalog metadata is read. ReelShort's stream data (each title's `start_play` object with its encrypted `play_info` blob, chapter ids, durations and snapshots) is returned unfiltered in the record's `extras` object, in the upstream shape, together with every other field the typed record does not model.
- **Params:** `id` (string, **required**) — Title id (24 hex characters) from reelshort-home, reelshort-shelf or reelshort-search, or a reelshort.com movie or episode URL

### `reelshort_search`

- **HTTP:** `GET /reelshort/search`
- **What:** Search ReelShort short dramas by title. Searches ReelShort (reelshort.com) short dramas by keyword and returns 12 titles per page: id, title, description, cover, link, episode count, tags, plays and favorites, with the page, page count and an approximate total. The search is fuzzy and the total varies between calls. Only public catalog metadata is read. ReelShort's stream data (each title's `start_play` object with its encrypted `play_info` blob, chapter ids, durations and snapshots) is returned unfiltered in the record's `extras` object, in the upstream shape, together with every other field the typed record does not model.
- **Params:** `keywords` (string, **required**) — Title text to search for, up to 100 characters; `language` (string, optional) — Site locale, one of: en, es, pt, fr, de, it, ja, ko, th, id, tr, ar, ru, pl, ro, cs, bg, vi, zh-TW; defaults to en. Titles and tags are translated; `page` (integer, optional) — Page number, 1 to 200; defaults to 1. Each page holds 12 titles

## DramaBox (3)

### `dramabox_drama`

- **HTTP:** `GET /dramabox/drama`
- **What:** Get a DramaBox short drama and its episodes. Returns one DramaBox short drama: title, description, cover, link, language, episode count, lifetime views, follows, tags, genres, listing times, the languages it is available in, the episode list with each episode's number, id, duration, free flag and thumbnail, and related titles. Only public catalog metadata is read; no playable video is returned.
- **Params:** `id` (string, **required**) — Title id (digits) from any DramaBox list, or a dramabox.com drama URL

### `dramabox_rank`

- **HTTP:** `GET /dramabox/rank`
- **What:** Get a DramaBox ranking list. Returns one DramaBox ranking list from the DramaBox Android app API: the available tabs (Most Trending, Top Searched, New Releases) and 20 ranked titles, each with its id, title, description, cover, website link, episode count, tags, protagonist, rank position, hot metric, library flag and listing times. Pass a tab's type as rank_type to read that tab. Only public catalog metadata is read; no playable video is returned.
- **Params:** `rank_type` (integer, optional) — Ranking tab: 1 (Most Trending), 2 (Top Searched), 3 (New Releases); omit for the default tab

### `dramabox_search`

- **HTTP:** `GET /dramabox/search`
- **What:** Search DramaBox titles and performers. Searches the DramaBox Android app API and returns one page of mixed results: book rows (id, title, description, cover, website link, tags, protagonist) and performer rows (id, name, avatar, series count), plus an is_more flag for the next page. The keyword is trimmed and truncated to 80 characters like the app; sort selects one of the app's result orderings. Performer ids can be passed to dramabox-performer. Only public catalog metadata is read; no playable video is returned.
- **Params:** `keyword` (string, **required**) — Search text, trimmed and truncated to 80 characters; `limit` (integer, optional) — Results per page; `page` (integer, optional) — One-based result page; `sort` (integer, optional) — Upstream result ordering mode; omit for the app default
