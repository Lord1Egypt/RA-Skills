# itchio-indie-game-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**12 endpoints across 1 platform group(s).**

## itch.io (12)

### `itchio_browse`

- **HTTP:** `GET /itchio/browse`
- **What:** Browse itch.io projects by native filter path. Follow paths from browse options or tag discovery. Supports all nine classifications and native filter/sort combinations with one-based pages. Returns the source order, project cards and native item count; an explicit empty page returns an empty array.
- **Params:** `page` (integer, optional) — Native one-based page; `path` (string, **required**) — Relative native catalog path, such as /games/top-rated/tag-horror

### `itchio_browse_options`

- **HTTP:** `GET /itchio/browse/options`
- **What:** Discover itch.io catalog filters and sorts. Returns all visible filter groups, source destination paths, five native sort choices, the current facet values and a tag-discovery reference. Tags form an open vocabulary; suggested tags are not an exhaustive list of creator tags. Follow returned paths to preserve the selected context.
- **Params:** `path` (string, **required**) — Relative native catalog path, such as /games or /tools/newest

### `itchio_bundle`

- **HTTP:** `GET /itchio/bundle`
- **What:** Get one itch.io co-op or charity bundle. Reads one native bundle page (/b/{id}/{slug}) and its complete contents feed: title, hosts, price and regular-price text, tiers, dates, fundraising goal and every included item.
- **Params:** `path` (string, **required**) — Native relative bundle path from itchio-sales, e.g. /b/4047/pay-what-you-want-bundle

### `itchio_catalog`

- **HTTP:** `GET /itchio/catalogs/{classification}`
- **What:** Get a native itch.io classification index. Reads public itch.io catalog metadata without account keys, purchases or creator administration.
- **Params:** `classification` (string, **required**) — Website catalog context

### `itchio_devlogs`

- **HTTP:** `GET /itchio/devlogs`
- **What:** Browse itch.io devlog posts. Reads one page of itch.io's site-wide devlog feed with the native sort, project-type and post-type filters: post id, title, URL, project, post type, summary, file details, comment and like counts and image.
- **Params:** `page` (integer, optional) — Native one-based page; `post_type` (string, optional) — Native post type; `project_type` (string, optional) — Native project type; `sort` (string, optional) — Native sort

### `itchio_project`

- **HTTP:** `GET /itchio/project`
- **What:** Get itch.io public project details. Returns source project ID, title, summary, project description, cover URL and every available More information row/link. Uses public HTTPS creator.itch.io project pages only; source schema metadata provides title fallback. Download instructions, community text, credentials and account/purchase/download requests are excluded.
- **Params:** `url` (string, **required**) — Public HTTPS creator.itch.io/project URL without query or fragment

### `itchio_project_data`

- **HTTP:** `GET /itchio/project/data`
- **What:** Get an itch.io project's public data.json. Reads the project's own compact public data.json (id, title, price, suggested price, original price and sale when discounted, authors, tags, screenshots, cover image and links) unchanged, after checking that it belongs to the requested project.
- **Params:** `url` (string, **required**) — Public HTTPS creator.itch.io project URL

### `itchio_project_devlog`

- **HTTP:** `GET /itchio/project/devlog`
- **What:** List an itch.io project's devlog posts. Reads one public project's devlog list (rendered in full on one page): each post's title, URL, date, author, likes, summary and image.
- **Params:** `url` (string, **required**) — Public HTTPS creator.itch.io project URL

### `itchio_sale`

- **HTTP:** `GET /itchio/sale`
- **What:** Get one itch.io sale. Reads one native sale or bundle-offer page (/s/{id}/{slug}): title, host, discount text, bundle price, start/end dates, purchasable flag, included project cards, fundraising goal and the page's other sales.
- **Params:** `path` (string, **required**) — Native relative sale path from itchio-sales, e.g. /s/215259/autumn-sale

### `itchio_sales`

- **HTTP:** `GET /itchio/sales`
- **What:** List itch.io sales and bundles. Reads the native sales, bundles or co-op bundles listing with the Goals filter: each promotion's id, type, title, path, author, discount, deal text, prices, end date, platforms, thumbnails and fundraising goal, plus the sales page's Editor's Picks. During site-wide sale events (such as Black Friday) itch.io replaces the default sales listing with a sale explorer; the response then carries the event header and its discounted project cards in event and games, and items is empty.
- **Params:** `goal` (string, optional) — Native Goals filter; `type` (string, optional) — Native listing type

### `itchio_search`

- **HTTP:** `GET /itchio/search`
- **What:** Search itch.io projects or jams. Reads one anonymous itch.io search results page: project cards (or jam cards for type=jams), the native match summary, active facet and every visible facet group with counts and the token to filter by. One facet at a time; combining/excluding facets needs an itch.io login and is not offered. Search is relevance-ranked and not an exhaustive listing.
- **Params:** `facets` (string, optional) — One native facet token from facet_groups, e.g. c.1, tg.platformer, p.web, m.free, ai.gfx (type=projects only); `jam_state` (string, optional) — Native jam state (type=jams only); `q` (string, **required**) — Search text, 1-200 characters; `type` (string, optional) — Native result type

### `itchio_tags`

- **HTTP:** `GET /itchio/tags/{classification}`
- **What:** Get native itch.io picker options. Reads public itch.io catalog metadata without account keys, purchases or creator administration.
- **Params:** `classification` (string, **required**) — Website catalog context
