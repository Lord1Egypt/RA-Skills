# meme-origin-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**2 endpoints across 1 platform group(s).**

## KnowYourMeme (2)

### `knowyourmeme_meme`

- **HTTP:** `GET /knowyourmeme/meme/{slug}`
- **What:** Get one Know Your Meme entry. Returns one Know Your Meme meme entry (knowyourmeme.com/memes/{slug}): the page title, canonical URL, description, every head meta tag and the JSON-LD article, the views, videos, images and comments counters, the added and updated timestamps with their users, the category, status, types, year, origin, tags and additional reference links, the navigation, every body section (About, Origin, Spread, Various Examples, Impact and so on) with its headings, text, HTML and links, the numbered footnotes, and the top images, videos, images and sub-entries the page lists. The slug is the last path segment of an entry URL. An unknown slug returns 404.
- **Params:** `slug` (string, **required**) — Entry slug

### `knowyourmeme_search`

- **HTTP:** `GET /knowyourmeme/search`
- **What:** Search Know Your Meme. Searches Know Your Meme (knowyourmeme.com/search) and returns one page of 16 tiles: the result heading, total result count, page, page size and total page count, whether another page follows, and for each tile its kind (entry, photo, video, news or editorial), category, URL, slug, title, image description, author, image and thumbnail URLs, comments link and, for photos, the entry it belongs to. context chooses entries (default), images, videos, news or editorials; sort chooses relevance (default), newest, oldest, views, chronological or reverse-chronological. The two chronological orders sort by the date a meme originated and apply to the entries context only. Each call reads one upstream page; request the next page with page. A page past the last returns 404; a search with no matches returns an empty items list.
- **Params:** `context` (string, optional) — What to search; `page` (integer, optional) — 1-based page of 16 results, 1-5000; `q` (string, **required**) — Search term, up to 200 characters; `sort` (string, optional) — Sort order
