# allrecipes-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**7 endpoints across 1 platform group(s).**

## AllRecipes (7)

### `allrecipes_author`

- **HTTP:** `GET /allrecipes/author`
- **What:** Get an AllRecipes author profile. Returns an AllRecipes author or editorial-team profile: name, job title, short and full biography, photo, social links, and the latest recipes and articles listed on the profile. Get the URL from a recipe's authors or reviewed_by fields. The page lists a fixed set of work with no further pages.
- **Params:** `url` (string, **required**) — AllRecipes author profile URL

### `allrecipes_categories`

- **HTTP:** `GET /allrecipes/categories`
- **What:** Browse AllRecipes categories. Discover native AllRecipes A–Z category links with alphabetical groups. Pass a returned full URL to allrecipes_taxonomy. No input or pagination.
- **Params:** _none_

### `allrecipes_cuisines`

- **HTTP:** `GET /allrecipes/cuisines`
- **What:** Browse AllRecipes cuisines. Browse the native AllRecipes World Cuisine root: child cuisine URLs, related categories and mixed editorial/recipe content. Follow returned URLs with allrecipes_taxonomy; only recipe_url is intended for allrecipes_recipe.
- **Params:** _none_

### `allrecipes_recipe`

- **HTTP:** `GET /allrecipes/recipe`
- **What:** Get an AllRecipes recipe. Returns an AllRecipes recipe: title, description, authors, prep/cook/total time, servings and yield, category and cuisine, breadcrumbs, ingredients (raw and split into quantity, unit and name), step-by-step instructions with photos, nutrition facts and the full nutrition label, aggregate rating, sample reviews, cook's notes, editorial intro, photo gallery, video, the document id for the reviews endpoint, and related recipes. Parsed from the recipe page's schema.org/Recipe structured data and its own markup.
- **Params:** `url` (string, **required**) — Canonical AllRecipes recipe URL, including its slug

### `allrecipes_reviews`

- **HTTP:** `GET /allrecipes/reviews`
- **What:** List AllRecipes recipe reviews. Returns one page of a recipe's reader reviews: star rating, text (plain and as published), quick-reaction chips, helpful and reply counts, reviewer display name and profile link, posted and edited times, and attached photos. Sort by newest, oldest, most helpful, most positive or least positive; filter by star rating and by reviews with photos; page with the returned next_cursor. Identify the recipe by doc_id (from the recipe, search or taxonomy endpoints) or by its URL.
- **Params:** `cursor` (string, optional) — next_cursor from the previous page; keep sort and the filters the same; `doc_id` (integer, optional) — AllRecipes document id of the recipe. Give this or url; `limit` (integer, optional) — Reviews per page; `sort` (string, optional) — Order of the reviews; `stars` (string, optional) — Comma-separated star ratings to keep, each 1 to 5; `url` (string, optional) — Canonical recipe URL. Give this or doc_id; `with_photo` (boolean, optional) — Only reviews that carry photos

### `allrecipes_search`

- **HTTP:** `GET /allrecipes/search`
- **What:** Search AllRecipes recipes. Searches AllRecipes by keyword, returning each matching recipe's id, document id, title, ratings count, star rating, tag, thumbnail image, and canonical URL (pass straight to the recipe endpoint's url param), plus the non-recipe article cards on the page. Pages of 24 cards: pass offset (0, 24, 48 ...) or the previous next_offset; an offset past the end is an empty result.
- **Params:** `offset` (integer, optional) — Index of the first result card (24 per page: 0, 24, 48 ...); use next_offset from the previous page; `q` (string, **required**) — Search query

### `allrecipes_taxonomy`

- **HTTP:** `GET /allrecipes/taxonomy`
- **What:** Browse AllRecipes taxonomy. Browse one native AllRecipes category, cuisine or topic URL obtained from discovery. Returns child and related links plus mixed editorial/recipe cards. Pass recipe_url to allrecipes_recipe; not every content URL is a recipe. No invented pagination, sorting or filters.
- **Params:** `url` (string, **required**) — Native HTTPS AllRecipes category, cuisine or topic URL returned by discovery
