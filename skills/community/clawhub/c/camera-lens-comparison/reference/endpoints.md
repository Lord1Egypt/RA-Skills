# camera-lens-comparison — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**3 endpoints across 1 platform group(s).**

## dpreview (3)

### `dpreview_compare`

- **HTTP:** `GET /dpreview/compare`
- **What:** Get a DPReview comparison column. Returns the comparison-tool column for one product id (specification rows) from DPReview's dpreview/v1 compare-column route.
- **Params:** `product_id` (integer, **required**) — Numeric product id from the products route.; `product_type` (string, optional) — Product type (default camera).

### `dpreview_product`

- **HTTP:** `GET /dpreview/product`
- **What:** Get one DPReview product. Returns one DPReview product record by numeric id with its specifications, brand, category, links and review references from the public WordPress REST API.
- **Params:** `context` (string, optional) — view (default) returns the full item; embed returns the short embed form.; `fields` (string, optional) — Comma-separated field names to keep in each item, such as id,slug,title,link; omit for every field.; `id` (integer, **required**) — Numeric product id from the products route.

### `dpreview_products`

- **HTTP:** `GET /dpreview/products`
- **What:** List DPReview camera and lens products. Returns DPReview's product database (cameras, lenses and more) from the public WordPress REST product endpoint with total counts, filtered by brand, category, price and any of the 80 published spec filters.
- **Params:** `after` (string, optional) — Only items published after this date, YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS.; `before` (string, optional) — Only items published before this date.; `brand` (string, optional) — Brand slug from the terms route (taxonomy brand).; `context` (string, optional) — view (default) returns the full item; embed returns the short embed form.; `exclude` (string, optional) — Comma-separated ids to leave out.; `fields` (string, optional) — Comma-separated field names to keep in each item, such as id,slug,title,link; omit for every field.; `include` (string, optional) — Comma-separated ids to return.; `offset` (integer, optional) — Skip this many items.; `order` (string, optional) — Sort direction (default desc).; `orderby` (string, optional) — Sort field (default date).; `page` (integer, optional) — 1-based page number; the response total_pages says how many exist.; `per_page` (integer, optional) — Items per page, 1 to 100 (upstream default 10).; `price` (string, optional) — Price band slug from the product-facets route: under-1000, under-2000, under-2500 or over-2500.; `price_max` (number, optional) — Maximum price.; `product_category` (string, optional) — Product category slug from the terms route (taxonomy product-category).; `search` (string, optional) — Full-text search text.; `slug` (string, optional) — Comma-separated slugs to return.; `sort` (string, optional) — Product sort order.; `spec` (string, optional) — Product spec filters as name=value pairs separated by semicolons, such as lens-mount=sonye;sensor-size=full-frame. Names are the 80 spec filters the site publishes (listed on the docs page); values come from the product facets route.
