# serp-keyword-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Endpoints this skill uses, grouped by platform. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**79 endpoints across 9 platform group(s).**

## Google (51)

### `google_ads_transparency_ad`

- **HTTP:** `GET /google/ads-transparency/ad/{advertiser_id}/{creative_id}`
- **What:** Google Ads Transparency ad detail. Returns one ad: format, first and last shown, variants, per-region delivery, and for political or EU-served ads the spend, impressions, paying countries, topic and targeting Google publishes.
- **Params:** `advertiser_id` (string, **required**) — Advertiser id starting with AR; `creative_id` (string, **required**) — Creative id starting with CR

### `google_ads_transparency_ads`

- **HTTP:** `GET /google/ads-transparency/ads`
- **What:** Google Ads Transparency ads list. Lists the ads of one advertiser or website domain from the Google Ads Transparency Center, with format, preview or image URL, first and last shown dates and days shown. Political ads also carry impressions and spend and need a region. Give exactly one of advertiser_id or domain. Page with next_cursor.
- **Params:** `advertiser_id` (string, optional) — Advertiser id starting with AR. Exactly one of advertiser_id or domain; `cursor` (string, optional) — next_cursor of the previous page, with the same filters; `domain` (string, optional) — Advertiser website domain. Exactly one of advertiser_id or domain; `format` (string, optional) — Ad format; `limit` (integer, optional) — Page size, default 40, at most 100; `platform` (string, optional) — Google platform; `political` (boolean, optional) — List political ads; `region` (string, optional) — ISO 3166-1 alpha-2 region the ads were shown in, required when political

### `google_ads_transparency_advertiser`

- **HTTP:** `GET /google/ads-transparency/advertisers/{advertiser_id}`
- **What:** Google Ads Transparency advertiser detail. Returns one advertiser: name, country, verification and, for political advertisers, the published identifiers and regions.
- **Params:** `advertiser_id` (string, **required**) — Advertiser id starting with AR

### `google_ads_transparency_advertisers_search`

- **HTTP:** `GET /google/ads-transparency/advertisers/search`
- **What:** Google Ads Transparency advertiser search. Searches the Google Ads Transparency Center for advertisers and website domains by name. Returns advertiser ids, names, countries and ad-count ranges, plus matching domains.
- **Params:** `limit` (integer, optional) — Maximum advertisers and maximum domains, default 10, at most 100; `q` (string, **required**) — Advertiser name or domain, at most 256 characters; `region` (string, optional) — ISO 3166-1 alpha-2 region the ads were shown in, default anywhere

### `google_ads_transparency_enums`

- **HTTP:** `GET /google/ads-transparency/enums`
- **What:** Google Ads Transparency accepted values. Returns the accepted region codes, platforms and formats of the Google Ads Transparency endpoints.
- **Params:** _none_

### `google_arts_asset`

- **HTTP:** `GET /google/arts/asset/{id}`
- **What:** Get a Google Arts & Culture asset. Returns the schema.googleapis.com CreativeWork metadata carried by the public artsandculture.google.com asset page: name, creator, description, canonical URL, image URL and dimensions, publisher and language. The id-only asset URL works without the slug. The upstream is a credential-free HTML GET with one ld+json block; no key, cookie, login or browser render.
- **Params:** `id` (string, **required**) — Arts & Culture asset ID, e.g. EwHxeymQQnprMg; `language` (string, optional) — Optional Arts & Culture UI language code, default en

### `google_arts_search`

- **HTTP:** `GET /google/arts/search`
- **What:** Search Google Arts & Culture. Searches the public Google Arts & Culture collection. The upstream is the credential-free XSSI JSON API at artsandculture.google.com/api/search; no key, cookie, login, browser render or session is used. Results are flattened into a results array with title, creator, image, absolute URL, relative path, subtype, group kind, id and slug for each item, and result_count after the 1..100 limit. Google ignores pagination on this API, so no page parameter is exposed.
- **Params:** `language` (string, optional) — Optional Arts & Culture UI language code, default en; `limit` (integer, optional) — Optional result count, clamped to 1..100; default 100; `q` (string, **required**) — Search query, e.g. monet

### `google_arts_story`

- **HTTP:** `GET /google/arts/story/{id}`
- **What:** Get a Google Arts & Culture story. Returns the schema.googleapis.com WebPage metadata carried by the public artsandculture.google.com story page: title, headline, description, canonical URL, creator/publisher, language and thumbnail. The upstream is a credential-free HTML GET with one ld+json block; no key, cookie, login or browser render. Story body content is not exposed because the page's ld+json does not carry it.
- **Params:** `id` (string, **required**) — Arts & Culture story ID, e.g. YgVBUtbq8PnjIA; `language` (string, optional) — Optional Arts & Culture UI language code, default en

### `google_books_search`

- **HTTP:** `POST /google/books/search`
- **What:** Search Google Books. Searches the public Google Books GData volume feed (alt=json) for books, authors, publishers, descriptions, identifiers, preview/purchase links and prices. The official Books API is excluded because its anonymous quota is exhausted; this endpoint uses the credential-free public feed. Supports the upstream query syntax such as intitle:, inauthor: and isbn:, plus max_results and start_index paging.
- **Params:** `option` (object, **required**) — Books search options
- **REST body:** Send the value of the MCP argument `option` directly as the JSON body; do not wrap it in a `option` property.

### `google_books_volume`

- **HTTP:** `GET /google/books/volume/{id}`
- **What:** Get a Google Books volume. Returns one Google Books volume by id from the public GData volume feed (alt=json): title/subtitle, authors, published date, publisher, description, language, page count, formats, categories, identifiers, preview/purchase/thumbnail links, viewability and prices. An unknown id is 404; an invalid id shape is 400.
- **Params:** `id` (string, **required**) — Google Books volume id

### `google_discussions`

- **HTTP:** `POST /google/discussions`
- **What:** Google Discussions and forums search. Returns normalized Google "Discussions and forums" (udm=18) cards. A browser-backed sidecar mints the short-lived trust cookie Google requires; each search is served over pooled HTTP browser profiles instead of rendering per request. Cards carry the thread title, forum/source, snippet, comment/age metadata and Google's redirect link; the redirect is resolved to the publisher URL when Google supplies a Location, otherwise the opaque Google link is kept and documented.
- **Params:** `option` (object, **required**) — Discussion search options
- **REST body:** Send the value of the MCP argument `option` directly as the JSON body; do not wrap it in a `option` property.

### `google_flights_search`

- **HTTP:** `GET /google/flights/search`
- **What:** Google Flights search. Searches Google Flights for a one-way or round-trip itinerary and returns the best_flights and other_flights lists with price, total duration, segments (airline, flight number, airports, local times, aircraft), layovers and emissions, plus the daily price_history Google shows for the route. For a round trip the listed itineraries are the outbound choices and the price is the round-trip total. Multi-city searches are not supported. A route with no flights returns empty lists.
- **Params:** `adults` (integer, optional) — Adults, default 1; all passengers together 1..9; `cabin` (string, optional) — Cabin class, default economy; `children` (integer, optional) — Children, default 0; `country` (string, optional) — Google result country ISO-2 code, default us; `currency` (string, optional) — ISO 4217 price currency, default USD; `departure_date` (string, **required**) — Outbound date YYYY-MM-DD, not in the past; `destination` (string, **required**) — Arrival airport IATA code; `infants_in_seat` (integer, optional) — Infants with their own seat, default 0; `infants_on_lap` (integer, optional) — Infants on an adult lap, default 0; `lang` (string, optional) — Google UI language code, default en; `limit` (integer, optional) — Maximum itineraries across best and other, 1..100, default 100; `origin` (string, **required**) — Departure airport IATA code; `return_date` (string, optional) — Return date YYYY-MM-DD; makes the search a round trip

### `google_hotels`

- **HTTP:** `POST /google/hotels`
- **What:** Search Google Hotels. Returns normalized hotel cards from the public Google Travel search page for a destination query. The upstream is a credential-free HTTP HTML page (no key, cookie, login or browser render); each card carries name, entity URL/id, displayed price, rating, review count, star class, stay dates, deal badge and amenities, with latitude/longitude, official website and description enriched from the page embedded entity data. Dates, guests and currency are not accepted because Google Travel encodes them in opaque state and this endpoint does not expose a parameter it cannot reproduce.
- **Params:** `hotelsOption` (object, **required**) — Hotel search options
- **REST body:** Send the value of the MCP argument `hotelsOption` directly as the JSON body; do not wrap it in a `hotelsOption` property.

### `google_hotels_entity`

- **HTTP:** `GET /google/hotels/entity/{id}`
- **What:** Get a Google Hotels entity. Returns the full profile for one hotel entity from the public Google Travel entity page. Use the entity_id returned by /google/hotels. The upstream is a credential-free HTTP HTML page (no key, cookie, login or render); the profile carries name, address, phone, coordinates, star class, rating/review count, current displayed price and stay dates, short/long descriptions, amenities, the compatible photo URL list plus structured photo_items, nearby_places (restaurants, attractions, airports and transit with distance and published walk/drive/transit times), official website, check-in/check-out times and stable Google ids. An unknown entity id returns 404; a challenge or malformed page returns 503.
- **Params:** `country` (string, optional) — ISO-2 country code; default us; `id` (string, **required**) — Hotel entity id from /google/hotels; `language` (string, optional) — Google UI language code; default en

### `google_hotels_reviews`

- **HTTP:** `GET /google/hotels/entity/{id}/reviews`
- **What:** Get Google Hotels reviews. Returns the recent review cards embedded in a hotel's Google Travel reviews page. Use the entity_id returned by /google/hotels. Each review carries author, avatar URL, rating, ISO date, text, language and review highlights when the upstream record includes them. The upstream server-renders about 20 recent reviews; it does not expose a working page cursor, so no page parameter is accepted and a limit only slices the current review set. An unknown entity id returns 404; a challenge or malformed page returns 503.
- **Params:** `country` (string, optional) — ISO-2 country code; default us; `id` (string, **required**) — Hotel entity id from /google/hotels; `language` (string, optional) — Google UI language code; default en; `limit` (integer, optional) — Review count, clamped to 1..20; default 20

### `google_image`

- **HTTP:** `POST /google/image`
- **What:** Google Image search API. Returns normalized Google Images results. A browser-backed sidecar mints the short-lived trust cookie Google requires; each image search is then served over pooled HTTP browser profiles instead of rendering per request. A stale token or a challenged egress is retried within the request, and the endpoint returns 503 when no usable upstream result is available.
- **Params:** `option` (object, **required**) — Image search options
- **REST body:** Send the value of the MCP argument `option` directly as the JSON body; do not wrap it in a `option` property.

### `google_images_about`

- **HTTP:** `GET /google/images/about`
- **What:** Google image provenance (About this image). Returns the About this image panel for one image: the pages where Google found it, the earlier uses, and for each page the title, URL, source, date, snippet and thumbnail. The token is the about_token of a result from the Google image endpoints.
- **Params:** `country` (string, optional) — Google result country ISO-2 code, default us; `lang` (string, optional) — Google UI language code, default en; `limit` (integer, optional) — Maximum pages to return; `token` (string, **required**) — about_token from a Google image result

### `google_lens_ai_mode`

- **HTTP:** `GET /google/lens/ai-mode`
- **What:** Google Lens AI Mode answer for an image. Uploads a public image to Google Lens and returns the AI Mode answer about it: the answer text, its sections when it has headings, the cited sources and the downloaded image metadata. The answer is AI-generated by Google, varies between calls and may be wrong. Follow-up questions and custom prompts are not supported.
- **Params:** `country` (string, optional) — Google result country ISO-2 code, default us; `image_url` (string, **required**) — Public http(s) URL of the image to ask about; `lang` (string, optional) — Google UI language code, default en

### `google_lens_exact`

- **HTTP:** `GET /google/lens/exact`
- **What:** Google Lens reverse image search (Exact matches). Reverse-image-searches a public image URL with Google Lens and returns the Exact matches (udm=48) grid plus the downloaded image metadata. Each card carries title, source/site name, date, display dimensions with parsed width/height, an opaque absolute Google goto redirect link, and the lazy-loaded gstatic thumbnail resolved from the page's inline image map. limit (1..100, default 100) truncates the parsed grid. This endpoint covers only the upstream Exact matches tab; Visual matches and All are separate surfaces, and AI Mode (udm=50) is a chat shell with no HTTP-first result surface and is not exposed. A page that explicitly reports no exact matches returns 200 with an empty exact_matches list; a real results page with zero cards and no no-results marker is an upstream error.
- **Params:** `country` (string, optional) — Google result country as an ISO-2 code. Default us; `image_url` (string, **required**) — Public http(s) URL of the image to reverse-image-search; `lang` (string, optional) — Google UI language code. Default en; `limit` (integer, optional) — Maximum exact matches to return, clamped to 1..100. Default 100

### `google_lens_languages`

- **HTTP:** `GET /google/lens/languages`
- **What:** List Google Lens's supported translation languages. Returns the complete source and target language sets Lens's overlay accepts for translation. Use a target_languages entry as target_language for /google/lens/translate. The two sets differ upstream: source_languages includes auto (detect language), target_languages does not.
- **Params:** _none_

### `google_lens_ocr`

- **HTTP:** `GET /google/lens/ocr`
- **What:** Read text from an image with Google Lens OCR. Reads the text Lens's overlay finds in a public image URL and returns the detected language, full text, paragraphs and lines with normalized bounding boxes, and detected-region boxes. Text is empty when the image has no readable text (for example a photo), which is a valid result; a response with no readable result is an upstream error. Image formats jpeg, png, gif, webp, bmp and tiff up to 20 MiB are accepted.
- **Params:** `image_url` (string, **required**) — Public http(s) URL of the image to read

### `google_lens_translate`

- **HTTP:** `GET /google/lens/translate`
- **What:** Translate text in an image with Google Lens. Translates the text Lens's overlay reads in a public image URL into target_language, which must be one of the target_languages returned by /google/lens/languages. Returns the source and target language, the original and translated text, and per-paragraph original text, translation, status and normalized bounding box. Lens may report same_language, empty_translation, or no_op_translation for individual paragraphs; the top-level status is the shared status or mixed.
- **Params:** `image_url` (string, **required**) — Public http(s) URL of the image whose text should be translated; `target_language` (string, **required**) — Target language code from the target_languages list returned by /google/lens/languages

### `google_lens_visual`

- **HTTP:** `GET /google/lens/visual`
- **What:** Google Lens reverse image search (Visual matches). Reverse-image-searches a public image URL with Google Lens and returns the Visual matches (udm=44) cards. Each result link is an absolute Google goto redirect URL that resolves to the publisher page when followed; no NID cookie is needed to follow it. This endpoint covers only the upstream Visual matches tab; All, Exact matches, About this image and AI Mode are separate upstream surfaces and are not exposed here. The image is downloaded by the API, not by Google, so any publicly reachable image host works. A page that explicitly reports no Visual matches returns 200 with an empty results list; a real results page with zero cards and no no-results marker is an upstream error, never an empty list.
- **Params:** `country` (string, optional) — Google result country as an ISO-2 code. Default us; `image_url` (string, **required**) — Public http(s) URL of the image to reverse-image-search; `lang` (string, optional) — Google UI language code. Default en

### `google_news`

- **HTTP:** `GET /google/news`
- **What:** Search Google News. Returns current Google News search results. Pages slice the finite result snapshot; they do not traverse the Google Search index. Results include title, source, publisher article URL, age, and thumbnail when available. Valid no-results searches and exhausted pages return an empty array. Locale defaults to country=us and lang=en. Returns 503 for blocked or malformed upstream responses.
- **Params:** `count` (integer, optional) — Results per page; defaults to 10, clamped to 1..50; `country` (string, optional) — Two-letter country code; defaults to us; `lang` (string, optional) — Google UI language; defaults to en; `page` (integer, optional) — 1-based page within the current finite result snapshot; defaults to 1; `q` (string, **required**) — Search query

### `google_news_search`

- **HTTP:** `POST /google/news`
- **What:** Search Google News with JSON. Restored JSON compatibility endpoint. Returns current Google News articles. Pages slice the finite current result snapshot. Uses the legacy result array and field names; no-results searches and exhausted pages return an empty result array.
- **Params:** `searchOption` (object, **required**) — Search options; keyword, language and country are required. limit defaults to 10 and is clamped to 10..100; page defaults to 1.
- **REST body:** Send the value of the MCP argument `searchOption` directly as the JSON body; do not wrap it in a `searchOption` property.

### `google_news_topic`

- **HTTP:** `GET /google/news/topic/{id}`
- **What:** Get a Google News topic RSS feed. Returns normalized articles from a Google News topic RSS feed. Pass a topic id returned by GET /google/news/topics; ids are opaque and not a fixed enum. This is not the keyword-search endpoint: GET/POST /google/news remain keyword search. The RSS article link is Google News' own redirect URL, not the resolved publisher URL; source is the feed's publication label. count is clamped to 1..200 and defaults to 100. An unknown or malformed topic id returns 404; a feed that comes back with no articles is an upstream error (503) and is not cached.
- **Params:** `count` (integer, optional) — Optional article count, clamped to 1..200; default 100.; `country` (string, optional) — Optional ISO-2 country code, e.g. us. Default us.; `id` (string, **required**) — Opaque Google News topic id returned by /google/news/topics; `lang` (string, optional) — Optional Google News language code, e.g. en. Default en.

### `google_news_topics`

- **HTTP:** `GET /google/news/topics`
- **What:** List Google News topics. Returns the complete topic discovery list from the Google News home page: topic id, title, Google News URL, and whether the topic is a featured top-story link or a navigation tab. Topic ids are opaque and page-derived; do not hard-code a subset. Use GET /google/news/topic/:id for a topic's RSS article feed. This is not keyword search; GET/POST /google/news remain the keyword-search endpoints.
- **Params:** `country` (string, optional) — Optional ISO-2 country code, e.g. us. Default us.; `lang` (string, optional) — Optional Google News language code, e.g. en. Default en.

### `google_ngrams`

- **HTTP:** `GET /google/ngrams`
- **What:** Get Google Ngram Viewer timeseries. Returns the public Google Ngram Viewer JSON timeseries for one or more comma-separated ngram queries. Corpus ids come from /google/ngrams/corpora; year bounds come from that response (currently 1500..2022). The JSON endpoint silently falls back to the default corpus for an unknown corpus, so the corpus is validated before IO.
- **Params:** `case_insensitive` (boolean, optional) — Case-insensitive match toggle; `content` (string, **required**) — Ngram query, 1-500 characters; comma-separated terms are supported; `corpus` (string, optional) — Corpus id from /google/ngrams/corpora; default en; `smoothing` (integer, optional) — Smoothing 0-10, 20, 30, 40 or 50; default 3; `year_end` (integer, optional) — Last year, 1500..2022; default 2019; `year_start` (integer, optional) — First year, 1500..2022; default 1800

### `google_ngrams_corpora`

- **HTTP:** `GET /google/ngrams/corpora`
- **What:** List Google Ngram Viewer corpora. Returns the complete corpus value space from the live Google Ngram Viewer selector, with labels, plus the server's minimum and maximum supported years. The JSON endpoint accepts these corpus ids; without this discovery an unknown corpus silently falls back to the default corpus.
- **Params:** _none_

### `google_scholar_author`

- **HTTP:** `GET /google/scholar/author/{id}`
- **What:** Google Scholar author profile. Returns a Google Scholar author profile: name, affiliation, verified email domain, interests, homepage, photo, citation totals, h-index and i10-index, citations per year, co-authors and one page of publications with venue, year, cited-by count and citation ids.
- **Params:** `id` (string, **required**) — Google Scholar author id, the user parameter of a profile URL; `lang` (string, optional) — Google UI language code, default en; `limit` (integer, optional) — Publications per page, 1..100, default 100; `page` (integer, optional) — 1-based page of publications, default 1, at most 100; `sort` (string, optional) — Publication order, default citations

### `google_scholar_search`

- **HTTP:** `GET /google/scholar/search`
- **What:** Google Scholar search. Searches Google Scholar and returns 10 results per page with title, link, snippet, publication line, authors with profile links, year, free full-text resource, cited-by count and the cites_id and cluster_id used to list citing works or all versions. total_results is approximate and filled for English pages only.
- **Params:** `cites_id` (string, optional) — cites_id of a result: list the works citing it; `cluster_id` (string, optional) — cluster_id of a result: list all its versions; `lang` (string, optional) — Google UI language code, default en; `page` (integer, optional) — 1-based page of 10 results, default 1, at most 100; `q` (string, optional) — Search query, at most 256 characters. Required unless cites_id or cluster_id is given; `sort` (string, optional) — Sort order, default relevance; `year_from` (integer, optional) — Earliest publication year, from 1800; `year_to` (integer, optional) — Latest publication year, not before year_from

### `google_search`

- **HTTP:** `POST /google/search`
- **What:** Google search API. Returns normalized Google web search results. A browser-backed sidecar mints the short-lived trust cookie Google requires; each search is then served over HTTP browser profiles instead of rendering per request. Google shows some automated requests a page whose organic results are replaced by other sites, so every search is compared with Google's Web view and its results are used when the two disagree; a search that cannot be confirmed returns 503. Google only shows the first 30 results without an account: (page-1)*limit must be at most 20, and a deeper page returns 400. link_source says whether link is the publisher's own URL, was rebuilt from the address shown on the result, or is Google's redirect. Rate limit is enforced at 1 request per second, and if the limit is exceeded a 429 status code is returned with rate limit headers.
- **Params:** `searchOption` (object, **required**) — Search options
- **REST body:** Send the value of the MCP argument `searchOption` directly as the JSON body; do not wrap it in a `searchOption` property.

### `google_shopping`

- **HTTP:** `POST /google/shopping`
- **What:** Google Shopping API. Returns normalized Google Shopping results. A browser-backed sidecar mints the short-lived trust cookie Google requires; each shopping search is then served over pooled HTTP browser profiles instead of rendering per request. A stale token or a challenged egress is retried within the request, and the endpoint returns 503 when no usable upstream result is available. The separate /google/shopping/detail product-detail endpoint remains deprecated.
- **Params:** `option` (object, **required**) — Shopping search options
- **REST body:** Send the value of the MCP argument `option` directly as the JSON body; do not wrap it in a `option` property.

### `google_shopping_product`

- **HTTP:** `GET /google/shopping/product`
- **What:** Google Shopping product detail. Returns the detail panel of one Google Shopping product: title, brand, rating, description, images, price range, merchant offers with price, delivery, returns and merchant rating, the rating breakdown, review topics, specs, features and variants. The product_token comes from a result of google/shopping. An expired token or unavailable product returns 404; search again for a new token.
- **Params:** `country` (string, optional) — Google result country ISO-2 code, default us; `lang` (string, optional) — Google UI language code, default en; `product_token` (string, **required**) — product_token of a Google Shopping search result

### `google_suggest`

- **HTTP:** `GET /google/suggest`
- **What:** Suggest Google search queries. Returns Google autosuggest query completions from the public unauthenticated suggest JSON endpoint. `source` selects the web, YouTube, or shopping suggestion list, and `rich=true` adds a type, relevance score, and short description to each suggestion.
- **Params:** `count` (integer, optional) — Suggestions to return; defaults to 10, clamped to 1..12; `country` (string, optional) — Google result country; defaults to us; `lang` (string, optional) — Google UI language; defaults to en; `q` (string, **required**) — Search query prefix; `rich` (boolean, optional) — Add Google's type, relevance score, and description to each suggestion; defaults to false; `source` (string, optional) — Suggestion source; defaults to web

### `google_translate`

- **HTTP:** `POST /google/translate`
- **What:** Translate text with Google Translate. Translates 1 to 5000 Unicode characters between any of Google Translate complete source and target language sets. sl defaults to auto and is validated against the source set; tl is required and validated against the target set (auto is rejected). Returns the translated text, detected source language, confidence, per-segment originals/translations and transliterations, alternative translations, and dictionary/definition/synonym/example data when Google Translate provides them for a single word or short phrase. The upstream is a credential-free HTTP JSON endpoint; no browser, key or cookie is used. Same-language text is accepted and returns the unchanged text.
- **Params:** `translateOption` (object, **required**) — Translation options
- **REST body:** Send the value of the MCP argument `translateOption` directly as the JSON body; do not wrap it in a `translateOption` property.

### `google_translate_batch`

- **HTTP:** `POST /google/translate/batch`
- **What:** Batch translate text with Google Translate. Translates 1 to 20 non-empty texts in one request using Google Translate's credential-free translate_a/t surface. Each text is at most 1000 characters and the total is at most 5000; sl defaults to auto and is validated against the source set; tl is required and validated against the target set. Returns one item per input in request order with the translated text and, when sl is auto, the per-item detected language. A different upstream row count, a non-array body, or a malformed row is an upstream error, never a partial success.
- **Params:** `batchOption` (object, **required**) — Batch translation options
- **REST body:** Send the value of the MCP argument `batchOption` directly as the JSON body; do not wrap it in a `batchOption` property.

### `google_translate_languages`

- **HTTP:** `GET /google/translate/languages`
- **What:** List Google Translate languages. Returns the complete upstream source and target language code/name sets used by POST /google/translate. Source includes auto (detect language); target excludes auto and includes regional codes such as zh-TW. The list is authoritative and changes only when Google ships a language update; do not hard-code a subset.
- **Params:** _none_

### `google_translate_tts`

- **HTTP:** `GET /google/translate/tts`
- **What:** Google Translate text-to-speech. Speaks 1 to 200 Unicode characters with Google Translate's public TTS endpoint and returns the MP3 bytes base64-encoded in a JSON envelope for REST/MCP parity. tl is required and validated against the Google Translate target language set; Google has voices for a subset of those languages, and a language without a voice is a typed upstream error (not an empty success). The upstream is credential-free HTTP; no browser, key or cookie is used.
- **Params:** `q` (string, **required**) — Text to speak, 1 to 200 characters; `tl` (string, **required**) — Target language code from /google/translate/languages target_languages

### `google_trends_categories`

- **HTTP:** `GET /google/trends/categories`
- **What:** Google Trends categories. Returns the top-level Google Trends categories as id and name pairs, such as 0 for All and 20 for Sports. These are the ids accepted by the Trending Now category filter.
- **Params:** _none_

### `google_trends_enums`

- **HTTP:** `GET /google/trends/enums`
- **What:** Google Trends enum metadata. Returns supported Google Trends enum values for explore/trending filters, including locations, date ranges, search types, categories, statuses, and sort modes.
- **Params:** _none_

### `google_trends_explore`

- **HTTP:** `POST /google/trends/explore`
- **What:** Google Trends explore data. Returns Google Trends keyword analytics: interest over time, interest by region, related queries, and related topics when available.
- **Params:** `request` (object, **required**) — Explore request
- **REST body:** Send the value of the MCP argument `request` directly as the JSON body; do not wrap it in a `request` property.

### `google_trends_explore_interest_by_region`

- **HTTP:** `POST /google/trends/explore/interest-by-region`
- **What:** Google Trends interest by region. Returns only the interest-by-region widget from the Google Trends Explore widget flow. Supports multiple comparison terms and returns an empty interest_by_region array when Google returns no rows.
- **Params:** `request` (object, **required**) — Explore request
- **REST body:** Send the value of the MCP argument `request` directly as the JSON body; do not wrap it in a `request` property.

### `google_trends_explore_interest_over_time`

- **HTTP:** `POST /google/trends/explore/interest-over-time`
- **What:** Google Trends interest over time. Returns Google Trends interest over time for 1 to 5 `keywords`. Optional inputs are `geo` (default worldwide), `time_range` (default `today 12-m`), `hl`, `tz`, `category` and `type` (`web`, `image`, `news`, `youtube` or `shopping`). Each time point carries a value per keyword, with a `has_data` flag.
- **Params:** `request` (object, **required**) — Explore request
- **REST body:** Send the value of the MCP argument `request` directly as the JSON body; do not wrap it in a `request` property.

### `google_trends_explore_related_topics`

- **HTTP:** `POST /google/trends/explore/related-topics`
- **What:** Google Trends related topics. Returns only the related topics widget from the Google Trends Explore widget flow. Returns an empty related_topics array when Google returns no topic rows for the requested term/filter combination.
- **Params:** `request` (object, **required**) — Explore request
- **REST body:** Send the value of the MCP argument `request` directly as the JSON body; do not wrap it in a `request` property.

### `google_trends_explore_rising_queries`

- **HTTP:** `POST /google/trends/explore/rising-queries`
- **What:** Google Trends explore rising queries. Returns the Rising related queries widget for one or more Google Trends explore terms. Returns an empty queries array when Google returns no rows for the requested term/filter combination.
- **Params:** `request` (object, **required**) — Explore request
- **REST body:** Send the value of the MCP argument `request` directly as the JSON body; do not wrap it in a `request` property.

### `google_trends_explore_top_queries`

- **HTTP:** `POST /google/trends/explore/top-queries`
- **What:** Google Trends explore top queries. Returns the Top related queries widget for one or more Google Trends explore terms. Returns an empty queries array when Google returns no rows for the requested term/filter combination.
- **Params:** `request` (object, **required**) — Explore request
- **REST body:** Send the value of the MCP argument `request` directly as the JSON body; do not wrap it in a `request` property.

### `google_trends_locations`

- **HTTP:** `GET /google/trends/locations`
- **What:** Google Trends locations. Returns the list of location codes that Google Trends supports, such as `US`, `HK` and `GB`, in `locations`. The Explore endpoints also accept `WORLDWIDE`, which appears in the list. It takes no parameters.
- **Params:** _none_

### `google_trends_trending`

- **HTTP:** `GET /google/trends/trending`
- **What:** Google Trends trending now data. Returns Google Trends Trending Now for a country or territory (`geo`, default `US`): each trend's query, rank, search traffic, status, start and update time, related terms and news articles, with explore and share links. Filter by time window, category and status, and choose the sort order.
- **Params:** `category` (integer, optional) — Trending category id; `geo` (string, optional) — Country/territory location code; `hl` (string, optional) — Google Trends UI locale; `limit` (integer, optional) — Maximum rows to return; `sort_by` (string, optional) — Sort mode; `status` (string, optional) — Trend status filter; `time_range` (string, optional) — Alias for window; `tz` (integer, optional) — Timezone offset minutes; `window` (string, optional) — Trend window

### `google_trends_trending_detail`

- **HTTP:** `POST /google/trends/trending/detail`
- **What:** Google Trends trending term detail. Returns the Explore detail widgets for a single trending term, including interest over time, regional interest, top/rising related queries, and related topics when Google returns them.
- **Params:** `request` (object, **required**) — Trending detail request
- **REST body:** Send the value of the MCP argument `request` directly as the JSON body; do not wrap it in a `request` property.

### `google_videos`

- **HTTP:** `GET /google/videos`
- **What:** Search Google video results. Returns Google video vertical results (title, platform, link, duration, age). Locale defaults to country=us and lang=en. Returns 503 when Google serves a challenge page or an unusable response.
- **Params:** `count` (integer, optional) — Results per page; defaults to 10, clamped to 1..50; `country` (string, optional) — Two-letter country code; defaults to us; `lang` (string, optional) — Google UI language; defaults to en; `page` (integer, optional) — 1-based page number; defaults to 1; `q` (string, **required**) — Search query

## Bing (5)

### `bing_images`

- **HTTP:** `GET /bing/images`
- **What:** Search Bing image results. Returns Bing image search results for a query string. Locale defaults to country=us and lang=en-us. Returns 503 when Bing serves a challenge page or unusable results.
- **Params:** `count` (integer, optional) — Results per page; defaults to 10, clamped to 1..50; `country` (string, optional) — Two-letter country code; defaults to us; `lang` (string, optional) — Bing UI language; defaults to en-us; `page` (integer, optional) — 1-based page number; defaults to 1; `q` (string, **required**) — Search query

### `bing_news`

- **HTTP:** `GET /bing/news`
- **What:** Search Bing news results. Returns Bing news search results for a query string. Locale defaults to country=us and lang=en-us. Returns 503 when Bing serves a challenge page or unusable results.
- **Params:** `count` (integer, optional) — Results per page; defaults to 10, clamped to 1..50; `country` (string, optional) — Two-letter country code; defaults to us; `lang` (string, optional) — Bing UI language; defaults to en-us; `page` (integer, optional) — 1-based page number; defaults to 1; `q` (string, **required**) — Search query

### `bing_search`

- **HTTP:** `GET /bing/search`
- **What:** Search Bing web results. Returns Bing web search results for a query string, including organic results, optional context panel data, related queries, people-also-ask questions, news modules, video modules, and page-based pagination. Empty optional blocks are omitted from the JSON response. Locale defaults to country=us and lang=en-us. Returns 503 on a genuine transport failure or challenge page. For multi-word queries Bing often returns a well-formed page that covers only part of the query; its results are returned as Bing sent them. Brave, DuckDuckGo and Yahoo search are more reliable for such queries. Queries that use the site: operator (for example site:gov.hu) are not supported: Bing serves a bot-verification challenge for them, so they are rejected with 400 before any request is made. Use the Brave (/api/v1/brave/search) or Yahoo (/api/v1/yahoo-search/search) search endpoints for domain-restricted searches instead.
- **Params:** `count` (integer, optional) — Results per page; defaults to 10, clamped to 1..50; `country` (string, optional) — Two-letter country code; defaults to us; `lang` (string, optional) — Bing UI language; defaults to en-us; `page` (integer, optional) — 1-based page number; defaults to 1; `q` (string, **required**) — Search query

### `bing_suggest`

- **HTTP:** `GET /bing/suggest`
- **What:** Suggest Bing search queries. Returns Bing autosuggest query completions for a query prefix. Locale defaults to country=us and lang=en-us. Suggestions are fetched from public Bing suggest endpoints and trimmed to the requested count. `rich=true` adds entity cards (name, description, image) where Bing shows them.
- **Params:** `count` (integer, optional) — Suggestions to return; defaults to 10, clamped to 1..12; `country` (string, optional) — Two-letter country code; defaults to us; `lang` (string, optional) — Bing UI language; defaults to en-us; `q` (string, **required**) — Search query prefix; `rich` (boolean, optional) — Add entity name, description, and image to suggestions Bing resolves to a known entity; defaults to false

### `bing_videos`

- **HTTP:** `GET /bing/videos`
- **What:** Search Bing video results. Returns Bing video search results for a query string. Locale defaults to country=us and lang=en-us. Returns 503 when Bing serves a challenge page or unusable results.
- **Params:** `count` (integer, optional) — Results per page; defaults to 10, clamped to 1..50; `country` (string, optional) — Two-letter country code; defaults to us; `lang` (string, optional) — Bing UI language; defaults to en-us; `page` (integer, optional) — 1-based page number; defaults to 1; `q` (string, **required**) — Search query

## Brave (5)

### `brave_images`

- **HTTP:** `GET /brave/images`
- **What:** Search Brave image results. Returns Brave image search results for a query string. Locale defaults to country=us and lang=en-us. Returns 503 when Brave serves a challenge page or unusable results. Each result's `extras` object returns every other field Brave's entry carries in the upstream shape (profile, thumbnail records, language, flags, snippets, cluster and structured-data records, and the unchanged markup of a snippet the typed field cleaned); a key the typed result models is never repeated.
- **Params:** `count` (integer, optional) — Results to return; defaults to 10, clamped to 1..50; `country` (string, optional) — Brave result country; defaults to us; `lang` (string, optional) — Brave UI language; defaults to en-us; `offset` (integer, optional) — Zero-based Brave result page; defaults to 0; `q` (string, **required**) — Search query

### `brave_news`

- **HTTP:** `GET /brave/news`
- **What:** Search Brave news results. Returns Brave news search results for a query string. Locale defaults to country=us and lang=en-us. Returns 503 when Brave serves a challenge page or unusable results. Each result's `extras` object returns every other field Brave's entry carries in the upstream shape (profile, thumbnail records, language, flags, snippets, cluster and structured-data records, and the unchanged markup of a snippet the typed field cleaned); a key the typed result models is never repeated.
- **Params:** `count` (integer, optional) — Results to return; defaults to 10, clamped to 1..50; `country` (string, optional) — Brave result country; defaults to us; `date_from` (string, optional) — Custom start date in YYYY-MM-DD; requires date_to; `date_to` (string, optional) — Custom end date in YYYY-MM-DD; requires date_from; `lang` (string, optional) — Brave UI language; defaults to en-us; `offset` (integer, optional) — Zero-based Brave result page; defaults to 0; `q` (string, **required**) — Search query; `time_range` (string, optional) — Preset time filter: any, day, week, month, year, or custom

### `brave_search`

- **HTTP:** `GET /brave/search`
- **What:** Search Brave. Returns web search results from Brave Search for a query string, along with offset-based pagination, related queries, discussions, videos, and the right-side knowledge card when Brave includes one. Use time_range for preset ranges or date_from/date_to for a custom YYYY-MM-DD range. Brave cloaks result and discussion links behind search.brave.com/go/v1/ since 2026-11-25; each link is resolved to its destination URL in parallel (cloaked_url keeps Brave's link, url_cloaked marks the rare link that could not be resolved). Locale defaults to country=us and lang=en-us. Each result's `extras` object returns every other field Brave's entry carries in the upstream shape (profile, thumbnail records, language, flags, snippets, cluster and structured-data records, and the unchanged markup of a snippet the typed field cleaned); a key the typed result models is never repeated.
- **Params:** `country` (string, optional) — Brave result country; defaults to us; `date_from` (string, optional) — Custom start date in YYYY-MM-DD; requires date_to; `date_to` (string, optional) — Custom end date in YYYY-MM-DD; requires date_from; `lang` (string, optional) — Brave UI language; defaults to en-us; `offset` (integer, optional) — Zero-based Brave result page; `q` (string, **required**) — Search query; `time_range` (string, optional) — Preset time filter: any, day, week, month, year, or custom

### `brave_suggest`

- **HTTP:** `GET /brave/suggest`
- **What:** Suggest Brave search queries. Returns Brave autosuggest query completions for a query prefix. Locale defaults to country=us and lang=en-us. Suggestions are fetched from public Brave Search suggest JSON and trimmed to the requested count. `rich=true` adds entity metadata (name, description, category, image) where Brave resolves a suggestion to a known entity.
- **Params:** `count` (integer, optional) — Suggestions to return; defaults to 10, clamped to 1..12; `country` (string, optional) — Brave result country; defaults to us; `lang` (string, optional) — Brave UI language; defaults to en-us; `q` (string, **required**) — Search query prefix; `rich` (boolean, optional) — Add entity name, description, category, and image to suggestions Brave resolves to a known entity; defaults to false

### `brave_videos`

- **HTTP:** `GET /brave/videos`
- **What:** Search Brave video results. Returns Brave video search results for a query string. Locale defaults to country=us and lang=en-us. Returns 503 when Brave serves a challenge page or unusable results. Each result's `extras` object returns every other field Brave's entry carries in the upstream shape (profile, thumbnail records, language, flags, snippets, cluster and structured-data records, and the unchanged markup of a snippet the typed field cleaned); a key the typed result models is never repeated.
- **Params:** `count` (integer, optional) — Results to return; defaults to 10, clamped to 1..50; `country` (string, optional) — Brave result country; defaults to us; `date_from` (string, optional) — Custom start date in YYYY-MM-DD; requires date_to; `date_to` (string, optional) — Custom end date in YYYY-MM-DD; requires date_from; `lang` (string, optional) — Brave UI language; defaults to en-us; `offset` (integer, optional) — Zero-based Brave result page; defaults to 0; `q` (string, **required**) — Search query; `time_range` (string, optional) — Preset time filter: any, day, week, month, year, or custom

## DuckDuckGo Search (6)

### `duckduckgo_image`

- **HTTP:** `GET /duckduckgo/image`
- **What:** Search DuckDuckGo image results. Returns DuckDuckGo image results for a query string: title, source page URL, image URL, thumbnail, dimensions, and hostname, plus page-based pagination.
- **Params:** `page` (integer, optional) — 1-based page number, defaults to 1; `q` (string, **required**) — Search query; `region` (string, optional) — DuckDuckGo region/locale code, e.g. us-en, uk-en, wt-wt (worldwide, the default)

### `duckduckgo_news`

- **HTTP:** `GET /duckduckgo/news`
- **What:** Search DuckDuckGo news results. Returns DuckDuckGo news results for a query string: title, destination URL, source, excerpt, thumbnail, and relative/published time, plus page-based pagination.
- **Params:** `page` (integer, optional) — 1-based page number, defaults to 1; `q` (string, **required**) — Search query; `region` (string, optional) — DuckDuckGo region/locale code, e.g. us-en, uk-en, wt-wt (worldwide, the default)

### `duckduckgo_search`

- **HTTP:** `GET /duckduckgo/search`
- **What:** Search DuckDuckGo web results. Returns DuckDuckGo web search results for a query string: title, destination URL, description, and hostname, plus page-based pagination. DuckDuckGo wraps every result link in its own click-tracking redirect; this endpoint always returns the decoded destination URL, never the raw redirect link. Queries that use the site: operator are rejected with 400 before any request is made, because DuckDuckGo answers them with a human check; excluding a site with -site: works. Use the Brave (/api/v1/brave/search) or Yahoo (/api/v1/yahoo-search/search) search endpoints for domain-restricted searches instead.
- **Params:** `page` (integer, optional) — 1-based page number, defaults to 1; `q` (string, **required**) — Search query; `region` (string, optional) — DuckDuckGo region/locale code, e.g. us-en, uk-en, wt-wt (worldwide, the default); `safe_search` (string, optional) — Safe search level, defaults to DuckDuckGo's own moderate setting when omitted; `time_range` (string, optional) — Restrict results to a recency window

### `duckduckgo_shopping`

- **HTTP:** `GET /duckduckgo/shopping`
- **What:** Search DuckDuckGo shopping results. Returns DuckDuckGo shopping results for a query string: title, brand, merchant, description, price, rating, and review count, plus total page count. DuckDuckGo's shopping vertical is ad-funded, syndicated product listings, not organic content; every product link is wrapped in an ad-click-tracking redirect with no clean destination to unwrap, so no destination URL is returned. DuckDuckGo's own pagination token for this vertical is an opaque per-response blob rather than a plain page offset, so only the first page is supported.
- **Params:** `q` (string, **required**) — Search query; `region` (string, optional) — DuckDuckGo market code, e.g. us-en, uk-en

### `duckduckgo_suggest`

- **HTTP:** `GET /duckduckgo/suggest`
- **What:** Suggest DuckDuckGo search queries. Returns DuckDuckGo search-box autocomplete completions for a query prefix, in DuckDuckGo's own ranking order. DuckDuckGo never returns more than 8 suggestions per prefix.
- **Params:** `count` (integer, optional) — Suggestions to return; defaults to 8, clamped to 1..8; `q` (string, **required**) — Search query prefix; `region` (string, optional) — DuckDuckGo region code such as us-en, uk-en, de-de, or wt-wt (worldwide, the default)

### `duckduckgo_video`

- **HTTP:** `GET /duckduckgo/video`
- **What:** Search DuckDuckGo video results. Returns DuckDuckGo video results for a query string: title, destination URL, description, duration, thumbnail, publisher/uploader, published time, and view count, plus page-based pagination.
- **Params:** `page` (integer, optional) — 1-based page number, defaults to 1; `q` (string, **required**) — Search query; `region` (string, optional) — DuckDuckGo region/locale code, e.g. us-en, uk-en, wt-wt (worldwide, the default)

## Yahoo Search (6)

### `yahoo_search`

- **HTTP:** `GET /yahoo-search/search`
- **What:** Search Yahoo web results. Returns Yahoo web search results for a query string: title, destination URL, description, hostname, and the date Yahoo shows on the result (age), plus page-based pagination. Yahoo serves 7 results a page; position counts across pages, so page 2 starts at 8. Yahoo wraps every result link in its own click-tracking redirect; this endpoint always returns the decoded destination URL, never the raw redirect link.
- **Params:** `page` (integer, optional) — 1-based page number, defaults to 1; `q` (string, **required**) — Search query; `time_range` (string, optional) — Restrict results by recency. Omit for unfiltered ('Anytime').

### `yahoo_search_images`

- **HTTP:** `GET /yahoo-search/images`
- **What:** Search Yahoo image results. Returns Yahoo's image-search results for a query: title, direct image URL, the page hosting the image, source domain, thumbnail, and original image dimensions when available. Results are fetched from Yahoo's own server-rendered image-search page.
- **Params:** `q` (string, **required**) — Search query

### `yahoo_search_local`

- **HTTP:** `GET /yahoo-search/local`
- **What:** Search Yahoo local business results. Returns Yahoo's local-business-search results for a query: name, category, price range, address, phone, open status, rating, and review count. Location is resolved from the query text itself, the same way a user would type into Yahoo's own local search box (e.g. "pizza near seattle wa"), not a separate coordinate parameter. Results are fetched from Yahoo's own server-rendered local-search page.
- **Params:** `q` (string, **required**) — Search query, including any location intent

### `yahoo_search_news`

- **HTTP:** `GET /yahoo-search/news`
- **What:** Search Yahoo news results. Returns Yahoo's news-search results for a query: title, destination URL, description, source, and relative publish age. Results are fetched from Yahoo's own server-rendered news-search page (news.search.yahoo.com) -- a distinct product from the yahoo-news family, which covers the www.yahoo.com/news portal itself. Yahoo wraps every result link in its own click-tracking redirect; this endpoint always returns the decoded destination URL, never the raw redirect link.
- **Params:** `q` (string, **required**) — Search query

### `yahoo_search_suggest`

- **HTTP:** `GET /yahoo-search/suggest`
- **What:** Yahoo web search autocomplete suggestions. Returns Yahoo's own search-box autocomplete suggestions for a partial query: a flat list of suggested search terms, each optionally carrying knowledge-panel entity metadata (type, image, subtitle, description) when Yahoo resolves the term to a known company, place, product, or similar entity rather than a plain phrase.
- **Params:** `count` (integer, optional) — Number of suggestions to return, default 10, clamped to 1..20; `q` (string, **required**) — Partial search query to autocomplete

### `yahoo_search_videos`

- **HTTP:** `GET /yahoo-search/videos`
- **What:** Search Yahoo video results. Returns Yahoo's video-search results for a query: title, destination page URL, source domain, description, thumbnail, and duration. Results are fetched from Yahoo's own server-rendered video-search page.
- **Params:** `q` (string, **required**) — Search query

## Baidu (2)

### `baidu_search`

- **HTTP:** `GET /baidu/search`
- **What:** Search Baidu web results. Returns Baidu result cards for a query: title, destination URL, snippet, publisher, and date, with page-based pagination. Each result's `type` is `web` (standard pages), `video` (video cards), or `baike` (Baidu Baike encyclopedia entries); answer widgets such as weather, entity panels, and recommendation lists are not returned. Baidu challenges a portion of requests with a security verification page; the service retries and returns 503 if every attempt is challenged, so callers should retry on 503.
- **Params:** `page` (integer, optional) — 1-based result page; defaults to 1, maximum 10; `q` (string, **required**) — Search query

### `baidu_suggest`

- **HTTP:** `GET /baidu/suggest`
- **What:** Suggest Baidu search queries. Returns Baidu search-box autocomplete completions for a query prefix, in Baidu's own ranking order. Baidu never returns more than 10 suggestions per prefix; Chinese prefixes are supported.
- **Params:** `count` (integer, optional) — Suggestions to return; defaults to 10, clamped to 1..10; `q` (string, **required**) — Search query prefix

## Yandex (2)

### `yandex_search`

- **HTTP:** `GET /yandex/search`
- **What:** Search Yandex web results. Returns organic Yandex web results for a query: title, destination URL, display URL, and snippet, with page-based pagination. Advertisements are not returned. Yandex challenges a portion of requests with a captcha; the service retries and returns 503 if every attempt is challenged, so callers should retry on 503. Results are localized by Yandex to the location the request is made from.
- **Params:** `page` (integer, optional) — 1-based result page; defaults to 1, maximum 10; `q` (string, **required**) — Search query

### `yandex_suggest`

- **HTTP:** `GET /yandex/suggest`
- **What:** Suggest Yandex search queries. Returns Yandex search-box autocomplete completions for a query prefix, in Yandex's own ranking order. `lang` is the two-letter Yandex UI language (en, ru, tr, ...) and re-ranks the list; Yandex ignores codes it does not support.
- **Params:** `count` (integer, optional) — Suggestions to return; defaults to 10, clamped to 1..20; `lang` (string, optional) — Two-letter Yandex UI language, such as en, ru, or tr; defaults to en; `q` (string, **required**) — Search query prefix

## Qwant (1)

### `qwant_suggest`

- **HTTP:** `GET /qwant/suggest`
- **What:** Suggest Qwant search queries. Returns Qwant search-box autocomplete completions for a query prefix, in Qwant's own ranking order. `locale` selects the Qwant market (en_US, fr_FR, de_DE, en_GB, ...); Qwant ignores locale codes it does not support and uses its default market.
- **Params:** `count` (integer, optional) — Suggestions to return; defaults to 10, clamped to 1..10; `locale` (string, optional) — Qwant market locale in ll_CC form, such as en_US, fr_FR, de_DE, or en_GB; defaults to en_US; `q` (string, **required**) — Search query prefix

## Startpage (1)

### `startpage_suggest`

- **HTTP:** `GET /startpage/suggest`
- **What:** Suggest Startpage search queries. Returns Startpage search-box autocomplete completions for a query prefix, in Startpage's own ranking order. Startpage never returns more than 10 suggestions per prefix.
- **Params:** `count` (integer, optional) — Suggestions to return; defaults to 10, clamped to 1..10; `q` (string, **required**) — Search query prefix
