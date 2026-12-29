# epic-games-sale-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**7 endpoints across 1 platform group(s).**

## Epic Games Store (7)

### `epicgames_categories`

- **HTTP:** `GET /epicgames/categories`
- **What:** List the Epic Games Store genre category pages. Returns the store's content-service list of genre landing pages (41 on 2026-12-19: casual, open world, horror, rpg, ...) verbatim: each page's slug, title, tag name, description, FAQ and SEO data, in one of 16 store languages. pageData.tagName is the genre's tag name; epicgames-tags maps tag names to the numeric ids epicgames-search takes. Content only.
- **Params:** `locale` (string, optional) — Content language

### `epicgames_country`

- **HTTP:** `GET /epicgames/country`
- **What:** Get an Epic Games Store storefront country. Returns a storefront country from the store's own countryData query, verbatim: defaultCurrency, paymentCurrency and currencySymbolPlacement, and, when currency is given, that currency's decimals, code and symbol. All 250 ISO country codes are accepted by epicgames-search; only 41 return a regional price list and the rest are priced in USD. A country the store does not serve answers 404. Browse data only.
- **Params:** `country` (string, **required**) — Two-letter storefront country code; `currency` (string, optional) — Three-letter currency code whose decimals and symbol to include

### `epicgames_offer`

- **HTTP:** `GET /epicgames/offer`
- **What:** Get one Epic Games Store catalogue offer. Returns one catalogue offer from the storefront's own catalogOffer GraphQL query, verbatim: title, id, namespace, short and long description, technical details (system requirements text), offer type, status and dates, images, seller, slugs, tags with names, groups and aliases (the discovery source for epicgames_search tag ids), items, custom attributes, categories, page mappings and the regional price with formatted amounts and applied rules. namespace and id come from an epicgames_search element. An unknown namespace or id returns 404. Browse data only: nothing is claimed, purchased or redeemed.
- **Params:** `country` (string, optional) — Two-letter storefront country whose price is returned; `id` (string, **required**) — Offer id; `locale` (string, optional) — Store locale; `namespace` (string, **required**) — Catalogue namespace of the offer

### `epicgames_sale`

- **HTTP:** `GET /epicgames/sale/{slug}`
- **What:** Get an Epic Games Store sale page. Returns one sale's content-service page verbatim (for example holiday-sale: header with the sale dates, theme, SEO data, FAQ and modules), in one of 16 store languages. Sale slugs appear in the /sales-and-specials/<slug> links of epicgames-sales (for example holiday-sale); an unknown slug answers 404. Content only.
- **Params:** `locale` (string, optional) — Content language; `slug` (string, **required**) — Sale page slug

### `epicgames_sales`

- **HTTP:** `GET /epicgames/sales`
- **What:** Get the Epic Games Store sales and specials page. Returns the content-service definition of the Sales & Specials landing page verbatim: its header, theme, SEO data, FAQ and the modules (banners, offer groups and links to the current sale pages), in one of 16 store languages. Content only.
- **Params:** `locale` (string, optional) — Content language

### `epicgames_search`

- **HTTP:** `GET /epicgames/search`
- **What:** Search the Epic Games Store catalogue. Runs the storefront's own catalogue search (its searchStore GraphQL query) and returns the Catalog object verbatim: each offer's title, id, namespace, description, offer type, status and dates, images, seller, product and URL slugs, tag ids, items, custom attributes, categories, page mappings, regional price (with formatted amounts and applied rules) and promotion windows, plus paging with the total match count. Filter by free-text keywords, category path (games/edition/base|bundles/games|editors is the default; 23 paths work, among them games, addons, applications, software, engines and bundles, and several can be joined with |), numeric tag ids (names and groups from epicgames_tags; several ids joined with | must ALL match), offer type, coming-soon flag, price interval in minor units, contained-item namespace, namespace, release or effective date interval, on-sale and free-game flags, and sort by one of seven fields in either direction. Tags in each element carry id, name and group. count is capped by the store at 40. Offer ids and namespaces feed epicgames_offer; page slugs feed epicgames_product. Browse data only: nothing is claimed, purchased or redeemed.
- **Params:** `allowCountries` (string, optional) — Two-letter country the offers must be sold in; defaults to country; `category` (string, optional) — Store category path or a pipe-separated list; `comingSoon` (boolean, optional) — true for unreleased offers only, false for released offers only; `count` (integer, optional) — Page size, 1 to 40; `country` (string, optional) — Two-letter storefront country whose prices are returned; `effectiveDate` (string, optional) — Effective (listing) date interval [start,end] with ISO-8601 timestamps; `freeGame` (boolean, optional) — Only free offers; `itemNs` (string, optional) — Namespace of an item the offer contains, for example fn; `keywords` (string, optional) — Free-text search over offer titles and descriptions (at most 200 characters); `locale` (string, optional) — Store locale; `namespace` (string, optional) — Catalogue namespace to restrict the search to, for example fn; `offerType` (string, optional) — Offer type filter; `onSale` (boolean, optional) — Only offers currently on sale; `priceRange` (string, optional) — Price interval in minor units [min,max], either bound optional: [0,0] free, [1,] paid, [,2000] up to 20.00; `releaseDate` (string, optional) — Release date interval [start,end] with ISO-8601 timestamps; `sortBy` (string, optional) — Sort field; `sortDir` (string, optional) — Sort direction; `start` (integer, optional) — Zero-based offset of the first offer; `tag` (string, optional) — Numeric tag id (see epicgames-tags) or a pipe-separated list; every listed tag must match, for example 1216|1367 is Action AND RPG

### `epicgames_tags`

- **HTTP:** `GET /epicgames/tags`
- **What:** List Epic Games Store tags. Returns the store's live tag list from its own Catalog tags query, verbatim: each tag's numeric id (the value epicgames-search takes in its tag parameter), name in the requested locale, groupName (genre, feature, epicfeature, platform, event, subscription, usersay, accessibility, or null for ungrouped tags such as publisher sales), aliases, status and referenceCount (the number of offers carrying it). Filter by group, or by namespace for just the tags one product family uses, sort by referenceCount or name, and page with start and count (the whole list is under 999 tags). Tag names are translated by locale. Browse data only.
- **Params:** `count` (integer, optional) — Page size, 1 to 999; `group` (string, optional) — Tag group, for example genre, feature, platform; cannot be combined with namespace; `locale` (string, optional) — Store locale for tag names; `namespace` (string, optional) — Catalogue namespace whose offers' tags to list; cannot be combined with group or sort; `sortBy` (string, optional) — Sort field; `sortDir` (string, optional) — Sort direction; `start` (integer, optional) — Zero-based offset
