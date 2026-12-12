# StayAPI — Worked Examples for the Core Workflows

Each workflow shows the MCP tool sequence and the equivalent REST calls. REST examples assume:

```bash
BASE="https://api.stayapi.com"
# key comes from the environment — never inline the literal
AUTH=(-H "X-API-Key: $STAYAPI_API_KEY")
```

Dates in examples are placeholders — always use dates in the future, and pass the user's real dates when they gave any.

## Contents

1. [Destination lookup → hotel search (Booking)](#1-destination-lookup--hotel-search-booking)
2. [Hotel details & photos (Booking)](#2-hotel-details--photos-booking)
3. [Guest reviews & date-range backfill (Booking)](#3-guest-reviews--date-range-backfill-booking)
4. [Google Travel hotel search](#4-google-travel-hotel-search)
5. [Google reviews for a place](#5-google-reviews-for-a-place)
6. [Airbnb destination search, listing details & reviews](#6-airbnb-destination-search-listing-details--reviews)
7. [Hilton property → dated cash and full-points rewards](#7-hilton-property--dated-cash-and-full-points-rewards)
8. [HolidayCheck name → details or reviews](#8-holidaycheck-name--details-or-reviews)
9. [Marriott flexible dates → cheapest check-in dates](#9-marriott-flexible-dates--cheapest-check-in-dates)
10. [Kayak city → relative hotel-price calendar](#10-kayak-city--relative-hotel-price-calendar)

---

## 1. Destination lookup → hotel search (Booking)

Use when the user names a city/area and wants a hotel list. Two steps: resolve the destination, then search it.

**MCP**: `booking_lookup_destination(query="Lisbon")` → `booking_search_hotels(dest_id=-2167973, checkin=..., checkout=...)`

**REST**:

```bash
# Step 1 — free-form name → dest_id. Use the bare city name (no region/state suffix).
curl -sS "${AUTH[@]}" "$BASE/v1/booking/destinations/lookup?query=Lisbon"
# → {"success": true, "dest_id": -2167973, "dest_type": "CITY", ...}
# A "suggestions" array may accompany the resolved dest_id — the top-level dest_id is already
# the top match, so proceed with it; surface the alternatives only if the user's intent is
# genuinely unclear (e.g. "Springfield").

# Step 2 — search that destination for a stay window.
curl -sS "${AUTH[@]}" "$BASE/v1/booking/search?dest_id=-2167973&dest_type=CITY\
&checkin=2026-12-01&checkout=2026-12-04&adults=2&rooms=1\
&rows_per_page=25&offset=0&currency=USD"
```

Key parameters for `/v1/booking/search`:

- `dest_id` (required, **keep the minus sign**), `dest_type` (default `CITY`)
- `checkin`/`checkout` `YYYY-MM-DD` — omit both for an undated search, but prices need dates; `checkin` alone is one night; `checkout` alone, a past `checkin` or over 90 nights is a 400 (MCP requires both)
- `adults` (default 2), `children` + `children_ages` ("5,8"), `rooms`
- `rows_per_page` (1–100, default 25) + `offset` for pagination
- `currency`, `language` (`en-us`, `pt-br`: two letters plus optional two-letter region)

**Reading the search response** — the hotel rows are nested at `data.hotels` (with `data.pagination` beside them), not at the top level. Traps observed in live responses:

- The envelope's top-level `hotel_id` is always `null` on search — per-hotel ids live inside `data.hotels[]`. Hand those to details / rooms / reviews / photos below.
- `price.amount` is the **total for the whole stay**, not a nightly rate — reporting it as per-night is a silent, high-impact error. It can also carry float artifacts (`439.9400000000001`); show `price.display` or round before presenting.
- Results arrive in Booking's default "recommended" ranking and there is **no sort parameter**. For "top 3 by price/rating", over-fetch (`rows_per_page` up to 100) and sort client-side — and say which ranking you used.
- Use `data.pagination.has_next_page` to page. `total_results` is Booking's match count (null if unavailable), but only offsets 0–1000 are served.

## 2. Hotel details & photos (Booking)

Use `hotel_id` when you have it. Only fall back to URL resolution when the user gave a URL and nothing else.

**MCP**: `booking_hotel_details(hotel_id="1331780")` · `booking_hotel_photos(hotel_id="1331780")` — both also accept `url=` directly (slower).

**REST**:

```bash
# From a URL? Resolve once, cache the id (slow: 5–40 s).
curl -sS "${AUTH[@]}" \
  "$BASE/v1/booking/hotel/url-to-id?url=https://www.booking.com/hotel/th/baan-coconut.html"
# → {"hotel_id": "...", ...}

# Compact details (v2, hotel_id only — it rejects url=):
curl -sS "${AUTH[@]}" "$BASE/v2/booking/hotel/details?hotel_id=1331780"

# Full photo gallery — signed, ready-to-use URLs at three sizes:
curl -sS "${AUTH[@]}" "$BASE/v2/booking/hotel/photos?hotel_id=1331780"

# Room types without dates:
curl -sS "${AUTH[@]}" "$BASE/v1/booking/hotel/room-types?hotel_id=1331780"
# Room availability & rates for selected dates:
curl -sS "${AUTH[@]}" "$BASE/v1/booking/hotel/rooms?hotel_id=1331780&checkin=2026-09-11&checkout=2026-09-13"
```

For MCP, call `booking_hotel_room_types(hotel_id="1331780")` for the catalog and
`booking_hotel_rooms` for dated rates. Do not invent stay dates for a catalog-only
request, or interpret the returned catalog count as rooms available.

Booking photo URLs are signed per photo — return them as-is; never reconstruct an image URL from a photo id.

## 3. Guest reviews & date-range backfill (Booking)

**MCP**: `booking_hotel_reviews(hotel_id="1331780", sort="recent_desc", page=1, per_page=25)`

**REST**:

```bash
curl -sS "${AUTH[@]}" \
  "$BASE/v1/booking/hotel/reviews?hotel_id=1331780&page=1&per_page=25&sort=recent_desc"
```

Parameters:

- `page` (from 1) + `per_page` (1–25); response carries `has_next_page` (false on an empty page). An unknown `hotel_id` is a 404 (MCP `no_results`)
- `sort`: default is Booking's "most relevant" ordering; `recent_desc` (newest first), `recent_asc`, `score_desc`, `score_asc`
- `language`: language group (e.g. `en`); regional variants share a group. Omit for all languages.
- `include_stay_dates=true` adds each review's check-in/out dates

**Date-range backfill pattern** ("all reviews from the last 12 months"): request `sort=recent_desc`, walk `page=1,2,3…` collecting reviews, and stop as soon as a page's oldest `reviewed_date` is older than the cutoff. Deduplicate by opaque review `id` across pages. Relevance order can change and pages can overlap; do not use it for exhaustive date backfills.

## 4. Google Travel hotel search

Priced availability from Google Travel (Google's hotel search) — good default when the user wants a market-wide price scan rather than one platform.

**MCP**: `google_travel_search(query="hotels in Phuket", check_in="2026-09-11", check_out="2026-09-13")`

**REST**:

```bash
curl -sS "${AUTH[@]}" -G "$BASE/v1/google_travel/search" \
  --data-urlencode "query=hotels in Phuket" \
  -d check_in=2026-09-11 -d check_out=2026-09-13 -d adults=2 -d currency=USD -d min_rating=4.0
```

- `query` is free text ("hotels in Phuket", "maldives hotels"); `check_in`/`check_out` are an optional pair (check-in today to 330 days ahead — later is `invalid_input` / REST 400 — checkout after checkin) — without them Google picks default dates
- `min_rating` accepts only `3.5`, `4.0` or `4.5` (Google's own guest-rating filter); **there is no max-price filter** — filter the response client-side for price caps
- ~20 cards per page; `page` paginates (`has_more`). Pages can overlap slightly, so dedupe by `entity_token` if you merge them

For a deep-dive on one property (review histogram, photo gallery, rate band, room offers, similar hotels, nearby POIs), pass a card's `entity_token` to the other `google_travel_*` tools, or resolve one by name with `google_travel_resolve`. See [tools.md](tools.md#google-travel).

## 5. Google reviews for a place

**MCP**: `google_reviews_for_place(query="Bellagio Las Vegas")` — or `data_id=` if known.

**REST** — two entry points depending on what you have:

```bash
# Have only a name? search-and-review resolves it and returns the first page + data_id:
curl -sS "${AUTH[@]}" --get "$BASE/v1/google_reviews/search-and-review" \
  --data-urlencode "query=Bellagio Las Vegas"

# Have a data_id (from the call above or a Maps URL)? Paginate with it:
curl -sS "${AUTH[@]}" "$BASE/v1/google_reviews/reviews?data_id=0x80c8c430cb5147bd:0x82f2c7c5d9d10d84&sort_by=newest"
```

Pagination via `next_page_token` works only on the `data_id` path — so for multi-page pulls, always capture the `data_id` from the first response and continue with `/reviews`.

Details that matter for review requests:

- `sort_by`: `most_relevant` (default), `newest`, `highest_rating`, `lowest_rating`. "Recent reviews" requires `sort_by=newest` — the default is relevance order, which will quietly return old reviews.
- **Many Google reviews are rating-only** (`text: null`) — a page of 8 may hold only 2–3 with prose. When the user asks for N snippets, keep paginating until you have N with text.
- **Check `iso_date_source` before trusting `iso_date`.** `review` = Google's exact creation time, best-effort on every page; `photo` = photo upload time (not guaranteed creation time), null = only the relative `date`. Some reviews keep photo/null dates. Do not treat either as an exact creation-date filter; keep paging and explicitly handle unresolved dates in a backfill.
- **Edited reviews reorder by edit time**, while `iso_date` keeps the *original* post date — a review "edited 6 hours ago" can carry `iso_date: 2018-…`. A paginate-until-cutoff backfill on Google reviews must tolerate these outliers rather than stopping at the first old `iso_date`.
- **Two Google review surfaces exist**: this one (`google_reviews_for_place`) works for any place type — hotels, restaurants, attractions (paged from Google Travel when it knows the place, else Google Maps' first 5 reviews). `google_travel_reviews` is Google's hotel-only Travel surface (entity_token-keyed, supports topic filters). For a hotel either works: answer "Google reviews for X" with this one; use the travel one when you're already holding an `entity_token` or need topic/text filtering. See [tools.md](tools.md#google-travel).

## 6. Airbnb destination search, listing details, reviews & calendar

Use destination search when the user needs listings; it is not a property-name lookup. `location` is a city, neighborhood, or postal code (`30308`, `SW1A 1AA`). Each call returns one `page` (1–15, 18 listings) — Airbnb caps a search at ~270 listings. Airbnb URL→ID is instant — passing a URL costs nothing extra.

**MCP**: `airbnb_search_listings(location="Paris, France", check_in="2026-10-15", check_out="2026-10-18", adults=2, page=1)`

**REST**:

```bash
curl -sS "${AUTH[@]}" --get "$BASE/v1/airbnb/search" \
  --data-urlencode "location=Paris, France" \
  -d check_in=2026-10-15 -d check_out=2026-10-18 -d adults=2 -d currency=USD -d page=1
```

Keep requesting `page+1` while `has_next_page` is true (`total_pages` ≤ 15; a page past the last is an empty 200). Every page is a separate billed call, so stop once you have enough. To collect more listings than one search allows (e.g. thousands for a city), tile it with postal codes and page each one; results are centered on the location rather than bounded by it and can overlap, so dedupe by `listing_id`. `availability_verified` is always false; `page_scope` is deprecated (use `page`). A dated result exposes `displayed_price` only when `price_applies_to_requested_dates=true`; an undated result omits all prices.

**MCP**: `airbnb_listing_details(url="https://www.airbnb.com/rooms/22120898", check_in=..., check_out=...)` · `airbnb_listing_pricing(listing_id="22120898", check_in=..., check_out=...)` · `airbnb_listing_reviews(listing_id=22120898, sort_by="MOST_RECENT")` · `airbnb_listing_calendar(listing_id=22120898, months=3)`

**REST**:

```bash
# Details — check_in/check_out are REQUIRED (pricing is date-dependent); pick near-future
# dates if the user doesn't care:
curl -sS "${AUTH[@]}" --get "$BASE/v1/airbnb/listing/details-from-url" \
  --data-urlencode "url=https://www.airbnb.com/rooms/22120898" \
  -d check_in=2026-09-11 -d check_out=2026-09-13 -d adults=2 -d currency=USD

# Same by id: $BASE/v1/airbnb/listing/22120898/details?check_in=...&check_out=...

# Reviews — limit up to 50/page, offset-paginated:
curl -sS "${AUTH[@]}" \
  "$BASE/v1/airbnb/listing/reviews/22120898?limit=50&offset=0&sort_by=MOST_RECENT"
```

- `sort_by`: `BEST_QUALITY` (default) or `MOST_RECENT` — use `MOST_RECENT` for backfills, same stop-at-cutoff pattern as Booking.
- Per-listing `pricing`, `cancellation-policy`, `payment-methods`, `overview` and `photos` are on REST (same `/v1/airbnb/listing/…` shape) and MCP (`airbnb_listing_*`). For dates that cannot be booked, `pricing`, `cancellation-policy` and `payment-methods` return 200 with `available: false` and empty price/policy/payment data — check `available` before reading them.

## 7. Hilton property → dated cash and full-points rewards

Resolve a Hilton URL or search a place, then pass the seven-character
`hotel_code` to dated rooms. Request 1–9 rooms with the same 1–4 adults and
0–6 children per room; provide every child's age (0–17). Each returned offer
supports the requested count of one room type and rate plan. `price_basis` is
`per_room`; cash and points totals are per room, not group totals. Mixed types
or different parties per room are not combined. It returns starting cash offers and full-points
standard/premium reward offers. It does not return all cash plans or Points & Money.

**MCP**: `hilton_hotel_url_to_id(url="https://www.hilton.com/en/hotels/lonhitw-hilton-london-park-lane/")` → `hilton_rooms(hotel_code="LONHITW", check_in="2027-11-12", check_out="2027-11-15", adults=2, currency="GBP")`

**REST**:

```bash
# Or start with /v1/hilton/search?query=London and use a returned hotel_code.
curl -sS "${AUTH[@]}" "$BASE/v1/hilton/rooms?hotel_code=LONHITW\
&check_in=2027-11-12&check_out=2027-11-15&adults=2&currency=GBP"
```

`per_night` is the stay average. Use `total` or `total_formatted` for the
upstream stay total; do not multiply the rounded nightly amount by nights.
`currency` is the requested display currency, while `native_currency` identifies
Hilton's source currency. A `pricing_scope` of `starting_rates` confirms the
cash starting-offer scope. `reward_rates` has explicit `points_total` and dated
`nightly_rates`; `points` is only the check-in night. Either offer list may be
empty, but every returned room has a verified offer. `members_only` and
`login_required` describe booking restrictions; no Hilton login is needed to
retrieve quotes. A missing starting cash offer can use a unique non-confidential
offer requiring neither sign-in nor Honors membership; other booking conditions
may apply. Rooms without a qualifying cash offer or rewards can be omitted.
Never infer mixed-payment costs or fifth-night benefits.

Check `availability_status` before interpreting offers. `unavailable` is a
successful completed query with `room_types: []`, `total: 0`, and an explanatory
`availability_message`; `native_currency` may be null. Report no availability
for that stay using the supplied message (no rooms, no rates, not bookable, or
no matching starting cash/points offers for the room count), without claiming
the cause is sold out or closed. Offer other dates or
properties if useful; do not retry the same query as a provider error. Unknown
or malformed availability still fails and follows the normal error policy.

## 8. HolidayCheck name → details or reviews

Search by name when the user does not have a UUID. Use the returned `hotel_id`
directly for details or reviews; the short provider URL returned by search is not
a URL-resolver input. URL resolution remains useful for a supported long
HolidayCheck hotel URL and is local only.

**MCP**: `holidaycheck_hotels_search(query="Alexa Hotel")` →
`holidaycheck_hotel_details(hotel_id="c6b63919-17b1-317d-a9e7-e69dbe195f2e")` or
`holidaycheck_hotel_reviews(hotel_id="c6b63919-17b1-317d-a9e7-e69dbe195f2e", sort="recent_desc", page=1)`

**REST**:

```bash
curl -sS "${AUTH[@]}" --get "$BASE/v1/holidaycheck/hotels/search" \
  --data-urlencode "query=Alexa Hotel" -d page=1

# Choose a returned hotel_id; details does not return prices or a photo gallery.
curl -sS "${AUTH[@]}" \
  "$BASE/v1/holidaycheck/hotel/details?hotel_id=c6b63919-17b1-317d-a9e7-e69dbe195f2e"

curl -sS "${AUTH[@]}" \
  "$BASE/v1/holidaycheck/hotel/reviews?hotel_id=c6b63919-17b1-317d-a9e7-e69dbe195f2e&page=1&sort=recent_desc"
```

Search accepts a trimmed 1–200-character query and one-based page; results are
fixed at ten rows. `available_count` means HolidayCheck's returned candidate set,
not every possible name match. Details preserve source descriptions, amenity
groups, contact/location data, check-in/out text, star-rating source, and the
provider summary. Reviews are fixed at ten items per page; `most_relevant` is
the default, while `recent_desc` is newest-first and paginates with `has_more`.
A supplied `review_date` is HolidayCheck's entry timestamp and `stay_date` is a
separate month. `original_language` and `language` are source locales, not a
translation guarantee. Owner replies are not returned.

## 9. Marriott flexible dates → cheapest check-in dates

Use when the user has a date window rather than fixed dates ("cheapest 3 nights
in Los Angeles in November with our MMP code"). There is no flexible-dates
endpoint: search once for property codes, then call the price calendar once per
property with the same code.

**MCP**: `marriott_bonvoy_search(latitude=34.045, longitude=-118.267, check_in="2027-11-01", check_out="2027-11-04", corporate_code="MMP", corporate_only=true)` → for each chosen `property_id`: `marriott_bonvoy_price_calendar(property_id="LAXJW", date_from="2027-11-01", date_to="2027-11-30", nights=3, corporate_code="MMP")` → confirm the pick with `marriott_bonvoy_rooms`.

**REST**:

```bash
curl -sS "${AUTH[@]}" "$BASE/v1/marriott/bonvoy/search?latitude=34.045&longitude=-118.267\
&check_in=2027-11-01&check_out=2027-11-04&corporate_code=MMP&corporate_only=true"
curl -sS "${AUTH[@]}" "$BASE/v1/marriott/bonvoy/price-calendar?property_id=LAXJW\
&date_from=2027-11-01&date_to=2027-11-30&nights=3&corporate_code=MMP"
```

One calendar call covers up to 36 check-in dates (`date_to` at most 35 days
after `date_from`); split longer windows. Rank only `available: true` dates by
`stay_total` (cash, before taxes and fees, property currency) or `points_total`
(whole stay, with `use_points=true` and no `corporate_code`). With a
`corporate_code`, every available date is priced under that code; an all-false
calendar means the property has no rate under it for that window, not an error.
Each call costs one credit, so budget one per property per window.

## 10. Kayak city → relative hotel-price calendar

1. Call `kayak_lookup_destination(query="Paris", limit=10)` and choose the intended city using country/region. Preserve its `city_id` string.
2. Call `kayak_buzz_calendar(city_id="36014")` with the chosen ID.
3. Present LOW/MEDIUM/HIGH as relative comparisons. Do not invent amounts, currency, or availability.

For property content, pass a canonical URL to details, photos, or amenities. Resolve once for reviews, then advance pages while `has_more` is true. Preserve review source and the 0–100 score scale. This flow does not fetch live room rates.

## Native Expedia / Vrbo destination discovery

1. Call the provider's `/destinations/lookup?query=` (Expedia MCP: `expedia_lookup_destination`) and preserve the selected `region_id` as a string.
2. Call `/search` (Expedia MCP: `expedia_search_hotels`) with region ID, required check-in/check-out and adults; follow the returned continuation pair. Cards are discovery, not confirmed availability; search currency is USD. Expedia cards carry a nullable lead `price` (`total` includes taxes/fees, `per_night` excludes them; compare with `total`); it is not a bookable offer. Vrbo search cards carry no price.
3. For Expedia property-name requests, use `/hotel/lookup?query=&region_id=` (MCP: `expedia_hotel_lookup`) and pass the selected property ID to reviews (MCP: `expedia_hotel_reviews`) or `expedia_hotel_rates` with stay dates. For children, pass `children_ages=[5, 8]` to MCP (REST rates use `children_ages=5,8`). Vrbo has no verified native property-name resolver. Its search returns internal `property_id` for reviews and rates separately from the public `listing_id` in canonical URLs.
4. To price a Vrbo listing, pass its internal `property_id` (from search or `/v1/vrbo/listing/extract-id`, never the public `listing_id`) to `expedia_hotel_rates` or REST `/v1/expedia/hotel/rates` with stay dates. Quote the rate plan's total price; it can include rental fees, so never multiply nightly by nights.

## Agoda hotel name to details, prices or reviews

Call `agoda_hotel_lookup(query="Banyan Tree Phuket")`, inspect the candidate names and locations, then pass the selected `hotel_id` to `agoda_hotel_details` for date-free source address, metadata and useful_information. Report null room counts/opening years as unavailable; never infer them from room offers or descriptions. Use `agoda_hotel_prices` with dates for availability, or pass the ID to the review tools. Lookup suggestions have no pagination and do not establish availability. When the caller already has a hotel URL, use `agoda_hotel_url_to_id` instead.

For destination discovery, use `agoda_search_hotels(city_id=16056, check_in="2027-05-15", check_out="2027-05-17")`. Choose dates appropriate to the current date and pass explicit occupancy. Paginate with page; inspect returned_count and total_filtered_hotels without inventing has_more. An unavailable card has null prices; lookup by name does not establish availability.

## Trip.com city search to reviews

Use `tripcom_search_hotels` with a Trip.com city ID, required stay dates,
currency, adults and rooms. Optionally pass `hotel_name` for a native name keyword within that city/stay. Only the first page is supported (up to 20 cards);
children are unsupported. Treat missing `price` as unknown, not sold out.
Compare source quoted payment amounts with their labels and `notes` for local charges; do not multiply rounded advertised
amounts. Pass a selected `hotel_id` to `tripcom_hotel_reviews` for guest context.

For Trip.com search, use `selected_room` as the card's selected offer, not full
room inventory. Preserve room names, bed text and source labels; displayed
guests are not capacity. Treat original prices as source crossed-out values,
and never infer refundability, breakfast or smoking policies from absent labels.

### Booking review aggregates

Use `booking_hotel_reviews_summary` (`/v1/booking/hotel/reviews/summary?hotel_id=`) for total reviews, grouped
languages, up to four traveler categories and up to ten topic counts. Use
`booking_hotel_review_scores` (`/v1/booking/hotel/reviews/scores?hotel_id=`) for overall/category scores and
`score_percentage`: five bands [9,10.1), [7,9), [5,7), [3,5), [1,3),
with labels Wonderful, Good, Okay, Poor, Very Poor and count/whole percent.
`score_distribution` is removed. Rounded percentages can sum near 100.
Available nonzero traveler score types are solo_traveller, couple, family, group_of_friends,
and review_category_business_travellers; business overlaps other groups.
Unavailable optional category scores are null. Returned nonzero traveler groups have a valid overall score. Zero-review hotels return 200 with total 0,
empty breakdowns and null overall; nonexistent IDs return 404. There is no
source selector or dedicated aggregate MCP tool.

## Hyatt URL to dated offers

Resolve a canonical Hyatt hotel URL with `hyatt_hotel_url_to_id(url=...)`, then call `hyatt_hotel_rooms(hotel_code=..., check_in=..., check_out=...)`. For award offers, add `rate_mode="awards"`; it returns quoted offers from the selected response and echoes the mode. Extraction returns `existence_verified: false`; it does not prove the hotel exists. Supply exact child ages when children travel; occupancy and explicit totals are per room. Preserve `points_total` and quoted cash/tax fields; do not multiply nightly points or turn null into zero. Exact verified empty awards are valid; cash-only or ambiguous awards failures are not no-awards results. Honor `rate_limited.retry_after`, and do not interpret returned cash/award flags as complete inventory. REST equivalents are `/v1/hyatt/hotel/url-to-id` and `/v1/hyatt/rooms`.

For flexible Hyatt points dates, call `hyatt_hotel_points_calendar(hotel_code=..., start_date=..., end_date=..., nights=...)`. It prices one room of one category, `STANDARD_ROOM` unless you pass `room_category` (`CLUB`, `STANDARD_SUITE` or `PREMIUM_SUITE`), and every inclusive arrival date in the requested 1–31-day window. A hotel without that category returns every date unavailable. Rank only `available: true` rows by `points_total`, which is the sum of dated `nightly_points`; `points` and `points_level` apply to the first night only. Use `hyatt_hotel_rooms(rate_mode="awards")` for detailed P+C quotes. Do not infer cash/P+C, hotel-wide availability, or account eligibility from the calendar.
