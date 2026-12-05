# wattpad-story-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**5 endpoints across 1 platform group(s).**

## Wattpad (5)

### `wattpad_categories`

- **HTTP:** `GET /wattpad/categories`
- **What:** List Wattpad story categories. Returns Wattpad's story categories (Romance, Fantasy, Fanfiction, Werewolf, ...) with id, name and English name. These ids are the values the category parameter of wattpad-search takes and the values in every story's category_ids. The list is read live from Wattpad.
- **Params:** _none_

### `wattpad_languages`

- **HTTP:** `GET /wattpad/languages`
- **What:** List Wattpad story languages. Returns the story languages Wattpad's search can filter by, each with its numeric id and native-script name (50 at the time of writing). These ids are the values the language parameter of wattpad-search takes.
- **Params:** _none_

### `wattpad_search`

- **HTTP:** `GET /wattpad/search`
- **What:** Search and browse Wattpad stories. Searches Wattpad's story catalog by text or browses it by ranking, category and language, and returns one page of stories: id, title, description, cover, link, author, votes, reads, comments, chapter count, completed and mature flags, language, category ids, tags and dates. Give at least one of query, filter, category or language. filter is hot, new or featured; category is an id from wattpad-categories; language is an id from wattpad-languages. limit is 1 to 100 (default 20) and offset pages the results: a text search reaches offset 9999, while browsing without a query is capped at 1500 results. Browse pages can hold fewer stories than limit (or none) because Wattpad filters after paging, so advance with next_offset rather than the item count.
- **Params:** `category` (integer, optional) — Category id from wattpad-categories, for example 4 for Romance; `filter` (string, optional) — Ranking: hot is currently popular, new is recently published, featured is Wattpad's featured stories; `language` (integer, optional) — Story language id from wattpad-languages, for example 1 for English; `limit` (integer, optional) — Page size, 1 to 100; defaults to 20; `offset` (integer, optional) — Zero-based result offset; below 10000 with query, below 1500 without; `query` (string, optional) — Text to search for in story titles, descriptions and tags, up to 200 characters

### `wattpad_story`

- **HTTP:** `GET /wattpad/story`
- **What:** Get a Wattpad story. Returns one Wattpad story's public details: title, description, cover, link, author, votes, reads, comments, chapter count, completed and mature flags, language, category ids, tags, first chapter id, last published date, rating and copyright codes, paywall flag and dates. story_id is the numeric id from the story's wattpad.com link; the full link is also accepted. A story that does not exist returns not found. Chapter text is never returned.
- **Params:** `story_id` (string, **required**) — Numeric Wattpad story id, such as 344352588; a wattpad.com/story link is also accepted

### `wattpad_user`

- **HTTP:** `GET /wattpad/user`
- **What:** Get a Wattpad author profile. Returns a Wattpad author's public profile: username, display name, bio, avatar, location, website, verified and ambassador flags, follower and following counts, votes received, published story count, reading list count and join date. username is the name from the author's wattpad.com/user/ link, case-insensitive. Authors with a private profile or who have opted out of crawling are not returned. An unknown author returns not found.
- **Params:** `username` (string, **required**) — Wattpad username from wattpad.com/user/{username}; a profile link or @name is also accepted
