# wish-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Endpoints this skill uses, grouped by platform. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**11 endpoints across 1 platform group(s).**

## Wish (11)

### `wishshop_collection_products`

- **HTTP:** `GET /wishshop/collections/{handle}/products`
- **What:** List Wish collection products. Returns products from one Wish (https://www.wish.shop) collection. The storefront URL is fixed server-side; `handle` is the collection's URL slug.
- **Params:** `handle` (string, **required**) — Collection handle; `limit` (integer, optional) — Maximum products, defaults to 50 and supports up to 250; `page` (integer, optional) — 1-based page, defaults to 1

### `wishshop_collections`

- **HTTP:** `GET /wishshop/collections`
- **What:** List Wish collections. Returns collections from Wish (https://www.wish.shop). The storefront URL is fixed server-side. Valid empty result pages return `200` with an empty collections array.
- **Params:** `limit` (integer, optional) — Maximum collections, defaults to 50 and supports up to 250; `page` (integer, optional) — 1-based page, defaults to 1

### `wishshop_page`

- **HTTP:** `GET /wishshop/pages/{handle}`
- **What:** Get a Wish static page. Returns one Wish static page by its `handle`: id, title, URL, plain-text content, and created, published and updated times. A missing handle returns 404. When `transport_mode` is `ssr_embedded`, `id` is omitted and the content is plain text taken from the page's rich-text blocks.
- **Params:** `handle` (string, **required**) — Page handle

### `wishshop_pages`

- **HTTP:** `GET /wishshop/pages`
- **What:** List Wish static pages. Lists Wish static pages, with `page` (from 1) and `limit` (default 50, max 250). Each page has handle, title, URL, plain-text content and timestamps. If `transport_mode` is `ssr_embedded`, items carry only `handle`, `url` and `updated_at`, so fetch a single page for its content.
- **Params:** `limit` (integer, optional) — Maximum static pages, defaults to 50 and supports up to 250; `page` (integer, optional) — 1-based page, defaults to 1

### `wishshop_product`

- **HTTP:** `GET /wishshop/products/{handle}`
- **What:** Get a Wish product. Returns product detail for one Wish (https://www.wish.shop) product handle. The storefront URL is fixed server-side; `handle` is the product's URL slug.
- **Params:** `handle` (string, **required**) — Product handle

### `wishshop_product_recommendations`

- **HTTP:** `GET /wishshop/products/{handle}/recommendations`
- **What:** List Wish product recommendations. Returns recommended products for one Wish (https://www.wish.shop) product handle. The storefront URL is fixed server-side.
- **Params:** `handle` (string, **required**) — Product handle; `intent` (string, optional) — Recommendation intent. Allowed values: related, complementary; `limit` (integer, optional) — Maximum products, defaults to 10 and supports up to 20

### `wishshop_products`

- **HTTP:** `GET /wishshop/products`
- **What:** List Wish products. Returns products from Wish's (https://www.wish.shop) product catalog. The storefront URL is fixed server-side. Valid empty result pages return `200` with an empty products array.
- **Params:** `limit` (integer, optional) — Maximum products, defaults to 50 and supports up to 250; `page` (integer, optional) — 1-based page, defaults to 1

### `wishshop_search_suggest`

- **HTTP:** `GET /wishshop/search/suggest`
- **What:** Get Wish search suggestions. Returns products, collections, and query suggestions from Wish's (https://www.wish.shop) predictive search. The storefront URL is fixed server-side.
- **Params:** `limit` (integer, optional) — Maximum results per type, defaults to 10 and supports up to 20; `q` (string, **required**) — Search query; `types` (string, optional) — Comma-separated suggestion types. Allowed values: product, collection, query

### `wishshop_sitemap_urls`

- **HTTP:** `GET /wishshop/sitemap/urls`
- **What:** List Wish sitemap URLs. Returns capped URL entries from Wish's (https://www.wish.shop) child sitemaps matching the requested type. The storefront URL is fixed server-side.
- **Params:** `limit` (integer, optional) — Maximum URL entries, defaults to 50 and supports up to 250; `type` (string, optional) — Sitemap type. Allowed values: all, products, collections, pages, blogs, agentic_discovery, other

### `wishshop_sitemaps`

- **HTTP:** `GET /wishshop/sitemaps`
- **What:** List Wish sitemaps. Returns child sitemap URLs from Wish's (https://www.wish.shop) `/sitemap.xml` index with inferred sitemap types. The storefront URL is fixed server-side.
- **Params:** _none_

### `wishshop_store`

- **HTTP:** `GET /wishshop/store`
- **What:** Get Wish store metadata. Returns storefront metadata for Wish (https://www.wish.shop). The storefront URL is fixed server-side, so no `url` parameter is accepted.
- **Params:** _none_
