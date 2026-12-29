# google-maps-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**5 endpoints across 1 platform group(s).**

## Google (5)

### `google_map_autocomplete`

- **HTTP:** `GET /google/map/autocomplete`
- **What:** Google Maps autocomplete API. Returns the suggestions Google Maps shows for a partial place name, address or search phrase, up to 5 in Google's order. A `place` has coordinates and usually a `place_id` for the place, reviews and photos endpoints; a `chain` is a brand with several locations and a `query` is a search phrase, both for /google/map/search. Send `latitude` and `longitude` to rank nearby places first. No match returns an empty `suggestions` list.
- **Params:** `country` (string, optional) — ISO-2 country code the ranking leans towards; other countries can still appear; `language` (string, optional) — Google UI language code for names and addresses; `latitude` (number, optional) — Latitude to rank nearby places first. Requires longitude.; `longitude` (number, optional) — Longitude to rank nearby places first. Requires latitude.; `q` (string, **required**) — Partial place name, address or search phrase, 1 to 200 characters; `radius` (integer, optional) — Size in metres of the area around the coordinates that ranks first, default 5000. A preference, not a limit. Requires latitude and longitude.

### `google_map_place`

- **HTTP:** `GET /google/map/place/{place_id}`
- **What:** Google Maps place details API. Returns the Google Maps details of one place by its Google `place_id`: name, categories, address, coordinates, phone, website, description, image, amenities, rating, review count, the number of reviews per star rating, and opening hours for the next seven days. `rating` is `null` when the place has no aggregate rating on Google; `opening_hours` is left out when Google lists none.
- **Params:** `place_id` (string, **required**) — Google Place ID

### `google_map_place_photos`

- **HTTP:** `GET /google/map/place/{place_id}/photos`
- **What:** Google Maps place photos API. Returns the photos Google shows signed-out visitors for a specified place_id: the cover image and short gallery on its Google Maps page, about 4 to 6 for a well-covered business. Each entry carries the image URL as served plus its pixel dimensions when reported; swap the trailing size suffix on the URL (e.g. `=w203-h100-k-no`) to request other dimensions. Contributor avatars and photos listed under reviews are excluded. This is the place page's image set, not a paginated archive feed. Rate limit is enforced at 1 request per second.
- **Params:** `limit` (integer, optional) — Maximum number of photos to return. Omit or 0 for all captured.; `place_id` (string, **required**) — Google Place ID

### `google_map_place_reviews`

- **HTTP:** `GET /google/map/place/{place_id}/reviews`
- **What:** Google Maps place reviews API. Returns the reviews Google shows for a specified place_id on Google Maps — usually 5 per sort order, each with its rating, text, reviewer, timestamp, and any photos the reviewer attached. Use `sort` for the newest, highest-rated or lowest-rated reviews instead of the most relevant. Photo-only reviews return an empty `text`. This is the first page of each order, not the full review archive, and there is no cursor. For the number of reviews per star rating, use `rating_histogram` on /google/map/place/{place_id}. Rate limit is enforced at 1 request per second.
- **Params:** `limit` (integer, optional) — Maximum number of reviews to return. Omit or 0 for all captured.; `place_id` (string, **required**) — Google Place ID; `sort` (string, optional) — Review order. Allowed values: most_relevant, newest, highest_rated, lowest_rated. newest goes by when each review was last edited.

### `google_map_search`

- **HTTP:** `POST /google/map/search`
- **What:** Google Maps search API. Searches Google Maps with a request body of `keyword` (required) plus optional `language` (default `en`) and `country` (an ISO-2 code such as `us`, default `us`). Each place has its name, place id, categories, address, coordinates, phone, website, rating and review count. `rating` is `null` when Google has no aggregate rating.
- **Params:** `mapSearchOption` (object, **required**) — Search options
- **REST body:** Send the value of the MCP argument `mapSearchOption` directly as the JSON body; do not wrap it in a `mapSearchOption` property.
