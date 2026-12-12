# StayAPI — Full Tool & Endpoint Catalog

Every capability, grouped by platform. Each row gives the MCP tool name and the REST equivalent under `https://api.stayapi.com`. All REST calls take the `X-API-Key` header; all MCP calls go through the connected `stayapi` server. One successful data call = one quota unit on either transport.

## Contents

- [Booking.com](#bookingcom)
- [Airbnb](#airbnb)
- [Expedia](#expedia) · [Vrbo](#vrbo)
- [Google Reviews](#google-reviews) · [Google Travel](#google-travel) · [Google Maps](#google-maps)
- [TripAdvisor](#tripadvisor)
- [HolidayCheck](#holidaycheck)
- [Accor (ALL)](#accor-all)
- [Radisson](#radisson)
- [Marriott Bonvoy](#marriott-bonvoy)
- [Hilton](#hilton)
- [IHG](#ihg) · [Wyndham](#wyndham)
- [Hyatt](#hyatt)
- [Kayak](#kayak)
- [WeHotel (Jin Jiang)](#wehotel-jin-jiang)
- [MakeMyTrip India](#makemytrip-india)
- [OpenTable](#opentable)
- [Agoda](#agoda) · [Trip.com](#tripcom) · [Ctrip](#ctrip) · [Meta](#meta)
- [Display (ChatGPT hotel cards)](#display-chatgpt-hotel-cards)
- [URL vs ID — which to pass](#url-vs-id--which-to-pass)
- [Quota, billing, and errors](#quota-billing-and-errors)
- [Connecting an MCP client](#connecting-an-mcp-client)

---

## Booking.com

| MCP tool | REST | What it does |
|---|---|---|
| `booking_lookup_destination` | `GET /v1/booking/destinations/lookup?query=` | Free-form name → signed `dest_id`. First step before search. Query bare city names. REST: blank `query` 400, no match 404 (MCP `no_results`). |
| `booking_search_hotels` | `GET /v1/booking/search?dest_id=` | Hotel list for a destination + stay window. `dest_id` is signed — keep the minus. MCP requires `checkin` and `checkout`; REST without dates is an undated search. `total_results` is Booking's real count; only offsets 0–1000 are served — page via `has_next_page`. Prices depend on `country_market` (default `US`) — keep it the same across search/rooms/prices. |
| `booking_hotel_details` | `GET /v2/booking/hotel/details?hotel_id=` | Compact one-hotel details. REST `data.description` (MCP top-level `description`) is the property description or `null` when unavailable. REST `data.check_in_time` / `data.check_out_time` (MCP top-level) are earliest check-in / latest check-out as `"HH:MM"`, or `null` when unavailable. REST `data.property_type` (MCP top-level `property_type`) is Booking's classification, e.g. `HOTEL`, `APARTMENT`, `HOLIDAY_HOME`, `CHALET`, or `null` when unavailable; accept future strings. v2 takes `hotel_id` only; resolve URLs first. |
| `booking_hotel_room_types` | `GET /v1/booking/hotel/room-types?hotel_id=` | Dateless room-type catalog: names, descriptions, beds, signed photos, facilities. MCP also accepts canonical `url`. Full `success/data/retrieved_at` envelope; unknowns null. `metadata.total_room_types` counts returned entries, not inventory; no rates or guest-capacity guarantees. Optional `language` defaults to `en-us` (`it` for Italian); two letters with an optional two-letter region, else rejected; translations may be unavailable. Every bed contains only `bed_type`, `count`, and `name_with_count`; `name_with_count` supplies localized text when available and is explicitly null otherwise. |
| `booking_hotel_rooms` | `GET /v1/booking/hotel/rooms?hotel_id=` | Room availability & rates for a stay, incl. `availability_summary.total_available_rooms`. Use the search's `country_market` so prices match. Recovered offers carry `inventory_scope="recommended"`; counts cover only those offers. `rooms[].facilities` is omitted; use the room-type catalog for amenities. `inventory_scope="desktop_listed"` means listed offers, not guaranteed completeness. `price.requires_sign_in` remains null without explicit evidence; Genius labels alone do not prove eligibility. Display totals may exclude charges: inspect `tax_basis`, `charges_included` and `charges_excluded`. Family/multi-room fit can be unknown. Each rate includes `cancellation_policy_title`, a localized plain-text cancellation-policy summary or null when unavailable, and `cancellation_deadline_date`, the property-local calendar date of the free-cancellation deadline (`YYYY-MM-DD`) or null when unavailable or not applicable. The date does not specify an exact cutoff time or time zone, or guarantee free cancellation throughout that day; refer to the rate policy for conditions. `refundable_until` remains an exact timestamp or null, and `cancellation_policy` is unchanged. An unknown `hotel_id` is `no_results` (REST 404). |
| `booking_hotel_reviews` | `GET /v1/booking/hotel/reviews?hotel_id=` | Paginated reviews: `page` ≥ 1, `per_page` 1–25; an empty page has `has_next_page: false`. `sort=recent_desc` for chronological backfill. Unknown hotel → `no_results` (REST 404). Review IDs are opaque strings; deduplicate by ID. Reviewer IDs, travel purpose and selected room photos are omitted. Unknown incentive status and unavailable reviewer review counts are null. |
| `booking_hotel_photos` | `GET /v2/booking/hotel/photos?hotel_id=` | Full gallery; signed URLs at three sizes. MCP: `limit` (default 20, `0` = all) + `size` to trim; `metadata.photo_count` = full total. Never rebuild photo URLs from ids. |
| `booking_hotel_reviews_summary` | `GET /v1/booking/hotel/reviews/summary?hotel_id=` | Total review count plus counts by language, traveler type and popular topic. |
| `booking_hotel_review_scores` | `GET /v1/booking/hotel/reviews/scores?hotel_id=` | Overall and per-category scores (staff, cleanliness, comfort, facilities, location, value_for_money, wifi), score bands, scores by traveler type. |
| `booking_hotel_facilities` | `GET /v1/booking/hotel/facilities?hotel_id=` | Property-wide facilities grouped by category, plus popular highlights. Room amenities are in the room-type catalog. |
| `booking_hotel_prices` | `GET /v1/booking/hotel/prices?hotel_id=&check_in=&check_out=` | Compact quote: `pricing_summary` (cheapest matching per-night / whole-stay **per-room** price when available) plus one flat entry per room/rate and `is_soldout`. Default supports valid family and multi-room requests. If family rows are priced but no rate has a verified whole-party fit, the successful response keeps those rows, has false/null `fits_requested_occupancy`, null summary monetary fields, and `tax_breakdown: []`; that is not sold out and must not be presented as a family quote. `occupancy_matched` is one-room only, selects a verified-fitting rate, and identifies it with `pricing_summary.block_id`. `desktop_public` is adults-only and one-room. It returns all listed Booking desktop rates, including Genius/member, supplied before-discount, and alternate-occupancy offers. Rows include `priced_guests` and `fits_requested_occupancy`. Formatted `total_price`, explicit `genius_price`, and supplied `before_discount_price` distinguish current, Genius, and comparison amounts. `rate_type` is `genius` or `listed`. Genius makes `requires_sign_in` true and other explicit provider evidence is preserved. Comparison prices do not prove bookability. Internal Booking rate, room, and supplier IDs are omitted. This mode does not establish checkout eligibility. Use `booking_hotel_rooms` for full rate objects and availability counts. Dates required (MCP `checkin`/`checkout`); `adults` 1–10, `rooms` 1–10. Confirmed sold out = success with `is_soldout: true`. |
| `booking_hotel_price_calendar` | `GET /v1/booking/hotel/price-calendar` | Booking's displayed daily average price for one property. Provide exactly one numeric `hotel_id` or canonical Booking URL, required inclusive `date_from`/`date_to` (today or later; 1–61 dates), adults 1–10 (default 2), rooms 1–10 (default 1), optional child ages 0–17 (count inferred, max 10), currency (USD default; USD/EUR/GBP/JPY/CAD/AUD/CHF/INR/CNY/SEK/KRW/AED/MXN/IDR, case-insensitive), and `market` (shopper country, ISO-3166 alpha-2, default `US`). Other codes are `invalid_input`. `US` returns the price level shown to U.S. shoppers; any other market returns the price level shown to shoppers outside the U.S., which is typically higher. Currency is independent of market; prices are rounded, indicative values. Returns complete ordered `{date, available, min_nights, average_price}` rows; unavailable price is null. A provider-confirmed unknown numeric ID is `no_results` (REST 404); inconclusive provider data is `upstream_error` (REST 502). It is not a tax/fee or whole-stay-total quote; it retains Booking's potentially rounded/compact display precision, and values can lack a symbol. |
| `booking_search_by_url` | `GET /v1/booking/search_by_url?url=` | Run a search from a Booking.com `searchresults.html` URL (destination, dates, guests, rooms, paging, `lang`, `selected_currency`, `nflt` filters read from it; `order` ignored). Same results as search. A hotel-page URL is `invalid_input` (REST 400). |
| — | `GET /v1/booking/hotel/url-to-id?url=` | Canonical hotel URL → numeric `hotel_id`. Slow: 5–40 s; cache the result. |

Reviews, summary and scores return empty success data for valid zero-review hotels and `NOT_FOUND` (MCP `no_results`) for nonexistent IDs; so do facilities and prices for an unknown hotel.

Every Booking `url` input must be a Booking.com hotel page, `https://www.booking.com/hotel/{cc}/{slug}.html`. Query strings, fragments, language suffixes (`.en-gb.html`) and a missing `https://` are normalized; anything else is `invalid_input` on `url` (REST 400).

## Airbnb

Airbnb `listing_id` values in REST and MCP responses are decimal strings, including nested listing data and error extensions, preserving all digits of 19-digit IDs. Keep IDs as strings in clients. REST paths accept the full decimal text. MCP accepts positive decimal strings (preferred) or legacy integer numbers up to `9007199254740991`; larger numbers, floats, and booleans are rejected. For example, pass `listing_id="1234567890123456789"`, never a JavaScript `Number` conversion.

| MCP tool | REST | What it does |
|---|---|---|
| `airbnb_search_listings` | `GET /v1/airbnb/search?location=` | Destination listings; `location` is a city, neighborhood or postal code. `page` 1–15 (18 per page) with `total_pages`/`has_next_page`; dedupe overlapping pages/areas by `listing_id`. Optional paired dates; undated results omit prices and neither mode verifies availability. No property-name lookup. |
| `airbnb_listing_details` | `GET /v1/airbnb/listing/{id}/details` or `/v1/airbnb/listing/details-from-url?url=` | Listing details. `check_in`/`check_out` required, ordered, check-in not in the past; `adults` 1–16, `children` 0–10, `infants` 0–5, `pets` 0–5. A listing that no longer exists → `no_results` (REST 404). URL parsing is instant. |
| `airbnb_listing_reviews` | `GET /v1/airbnb/listing/reviews/{id}` or `/v1/airbnb/listing/reviews-from-url?url=` | Reviews, `limit` 1–50, `sort_by=BEST_QUALITY\|MOST_RECENT`. REST `total_count` can be null (total unknown). |
| `airbnb_listing_pricing` | `GET /v1/airbnb/listing/{id}/pricing` or `/v1/airbnb/listing/pricing-from-url?url=` | Price of a stay: nightly rate, nights, fees, total (+ formatted), currency, breakdown. Same inputs as details. Unbookable dates (e.g. below the minimum stay) → `available: false` + `unavailability_reason`, `pricing: null`; check `min_nights` with `airbnb_listing_calendar`. |
| `airbnb_listing_cancellation_policy` | `GET /v1/airbnb/listing/{id}/cancellation-policy` or `/v1/airbnb/listing/cancellation-policy-from-url?url=` | Policy type, summary, refund milestones. `check_in`/`check_out`, `adults` 1–16, `currency`. Unbookable dates → `available: false`, empty policy. |
| `airbnb_listing_payment_methods` | `GET /v1/airbnb/listing/{id}/payment-methods` or `/v1/airbnb/listing/payment-methods-from-url?url=` | Payment methods and plans; same inputs as cancellation policy. Unbookable dates → `available: false`, empty lists. |
| `airbnb_listing_overview` | `GET /v1/airbnb/listing/{id}/overview` | No dates. Description, guest/bedroom/bed/bath counts, room arrangements. |
| `airbnb_listing_photos` | `GET /v1/airbnb/listing/{id}/photos` | No dates. Full gallery in display order with captions and room grouping. |
| `airbnb_listing_calendar` | `GET /v1/airbnb/listing/{id}/calendar` or `/v1/airbnb/listing/calendar-from-url?url=` | Daily availability from this month; `months=1..12` (default 12). No price quote. |

REST also has `extract-id`.

## Google Reviews

| MCP tool | REST | What it does |
|---|---|---|
| `google_reviews_for_place` | `GET /v1/google_reviews/reviews?data_id=` (by id) · `GET /v1/google_reviews/search-and-review?query=` (by name) | Google reviews for any place type (hotels, restaurants, attractions). Most places page 10 reviews at a time; some places only have their first 5 reviews (`has_more: false`). A `query` is resolved with Google Maps search (`location` 'lat,lng' biases it). Per review `iso_date_source`: `review` = exact time (best-effort on every page; `likes`/reviewer stats remain page-1-only), `photo` = photo upload hour or day, null = only the relative `date`. `sort_by`: `most_relevant` (default), `newest`, `highest_rating`, `lowest_rating`. `next_page_token` pagination works only on the `data_id` path — capture `data_id` from the first response and pass the token back unchanged with the same `sort_by`. |

REST `GET /v1/google_reviews/reviews-paginated?data_id=&pages=` fetches 1–10 pages in one call; `pages_fetched` can be lower than requested (the pages it got are kept), and while `has_more` is true continue with `/reviews` and the returned `next_page_token`.

This is the Maps place-review surface. For a hotel, `google_travel_reviews` (below) is an alternative with topic/text filters — use it when you already hold an `entity_token`; use this one to answer "Google reviews for X". Reviews can be rating-only (`text: null`), and edited reviews sort by edit time while `iso_date` keeps the original post date.

## Google Travel

Deep per-hotel data from Google Travel. Everything keys off an `entity_token` — get one from `google_travel_resolve` (name → candidates) or from a `google_travel_search` result card, then fan out. Tokens are opaque strings, including short `Cg…` and longer hotel/rental tokens; pass them exactly as returned. Tokens from similar can also be reused. Similar returns null for unsupported tokens; resolve by name instead.

| MCP tool | REST | What it does |
|---|---|---|
| `google_travel_resolve` | `GET /v1/google_travel/resolve` | Hotel name → `entity_token` candidates. First step. |
| `google_travel_search` | `GET /v1/google_travel/search` | Free-text search → ~20 hotel cards (rating, price, class, token each); dates (check-in up to 330 days ahead), guest-rating threshold (3.5/4.0/4.5), currency, pagination. No max-price filter — cap prices client-side. |
| `google_travel_summary` | `GET /v1/google_travel/summary` | Overall rating, review count, star histogram, per-topic sub-scores. |
| `google_travel_info` | `GET /v1/google_travel/info` | Identity/metadata: address, coordinates, phone, check-in/out times, website, Maps ids. |
| `google_travel_photos` | `GET /v1/google_travel/photos` | Photo gallery with dimensions. |
| `google_travel_prices` | `GET /v1/google_travel/prices` | Nightly rate, usual-price band, partner booking offers. Optional paired `check_in`/`check_out` (YYYY-MM-DD, check-in today to 330 days ahead — later is `invalid_input` / REST 400 — checkout later), `adults` 1–10 (default 2); omitted dates use Google defaults. |
| `google_travel_rooms` | `GET /v1/google_travel/rooms` | Room-level offers per booking site for one stay: each partner's rooms (own names, photos, bed/view features) with per-rate nightly + whole-stay price, `free_cancellation` (+ ISO `free_cancellation_until` when unambiguous), `breakfast_included`; `official` = hotel's own site. Same params/dates as prices; calling both with the same parameters is fast. Only partners with a Google sponsored listing have rooms (often 2–4). No offers → no_results. No links: to send the user to a site, use that partner's offer in `google_travel_prices`. |
| `google_travel_similar` | `GET /v1/google_travel/similar` | Similar hotels + rentals nearby, each with its own token to pivot to. |
| `google_travel_nearby` | `GET /v1/google_travel/nearby` | Nearby POIs (attractions, transit, airports, restaurants) with drive/walk times. |
| `google_travel_reviews` | `GET /v1/google_reviews/travel/reviews` | Google-authored reviews: text `query` filter, `topic` (from summary's `topics[].category`), `sort`, token pagination. Exact creation/edit dates are best-effort on every page; unavailable lookups retain photo/null dates. Keep filters identical across pages. |

## Google Maps

Places of any kind (restaurants, cafes, attractions, shops, hotels), keyed on the Google Maps `data_id` (`0x…:0x…`) — the same id `google_reviews_for_place` uses. A Google `place_id` (`ChIJ…`) is not accepted as input.

| MCP tool | REST endpoint | Notes |
|---|---|---|
| `google_maps_search` | `GET /v1/google_maps/search?query=` | Free text ("pizza near Times Square", "Eiffel Tower") → up to 20 ranked places per page: `data_id`, `place_id`, name, categories, address, coordinates, rating, review count, phone, website, `hours_today`, `open_state`, thumbnail. Optional `location` 'lat,lng' centres the search; `page` 1–10 (`has_more`; past the end = empty page); pages can overlap slightly, so dedupe by `data_id` if you merge them. Sponsored results excluded. |
| `google_maps_place` | `GET /v1/google_maps/place?data_id=` | Details: ids (`place_id`, `kg_id`, `maps_url`), categories, summary/description, address + `address_components`, timezone, phone (local / international / E.164), website, rating + `rating_histogram`, `review_topics` (mention counts), 7-day `hours` (today first, with dates) + `other_hours` (delivery/takeout), `open_state`, `attributes`, `action_links` (order/reserve), `photos`, `owner_name`, `places_inside` (each with its own `data_id`), `hotel` (class, check-in/out, amenities; null for non-hotels). No reviews — chain the same `data_id` into `google_reviews_for_place`. |

Use these for "what's near X / find places like Y / opening hours / phone / is it open"; for hotel prices and availability use Google Travel.

## TripAdvisor

| MCP tool | REST | What it does |
|---|---|---|
| `tripadvisor_geo_search` | `GET /v1/tripadvisor/geo-search` | Place name → `geo_id`. First step before area search. |
| `tripadvisor_search_hotels` | `GET /v1/tripadvisor/search` | Hotels in a `geo_id` area; each carries a `location_id`. Optional `check_in`/`check_out`: both or neither. |
| `tripadvisor_hotel_details` | `GET /v1/tripadvisor/hotel/details/{location_id}` or `…/hotel/details-from-url?url=` | One hotel's details, including highlighted amenities when available (not a complete list). No `contact.website` or `num_rooms`. URL→ID is instant. |
| `tripadvisor_hotel_subratings` | `GET /v1/tripadvisor/hotel/subratings/{location_id}` | Aggregate 1–5 ratings for location, rooms, value, cleanliness, service, sleep quality (null when unrated). None rated → `no_results` (REST 404). MCP also takes a hotel `url`. |
| `tripadvisor_hotel_reviews` | `GET /v1/tripadvisor/hotel/reviews/{location_id}` or `…/hotel/reviews-from-url?url=` | Paginated reviews with `language`. At most 20 per page; `per_page` above 20 is treated as 20. |
| `tripadvisor_hotel_prices` | `GET /v1/tripadvisor/hotel/prices/{location_id}` or `…/hotel/prices-from-url?url=` | Live provider offers (Booking, Agoda, …) for a required stay window. On search and prices, dates are YYYY-MM-DD, check-out after check-in, check-in not in the past (REST 400, MCP `invalid_input`). |

## HolidayCheck

Search by hotel name or resolve a supported hotel URL, then use its UUID directly.
Search is fixed at ten provider-returned candidates per page; `available_count`
is not an exhaustive total. The resolver is local and strips query/fragment; it
does not confirm hotel existence. Reviews are fixed at ten per page.
`original_language` and `language` are HolidayCheck-supplied locales and do not
guarantee translation.

| MCP tool | REST | What it does |
|---|---|---|
| `holidaycheck_hotels_search` | `GET /v1/holidaycheck/hotels/search` | Hotel-name matches with UUIDs for follow-up calls; `query` is trimmed 1–200 characters, `page` starts at 1, 10/page. `available_count` is provider-returned, not exhaustive. |
| `holidaycheck_hotel_url_to_id` | `GET /v1/holidaycheck/hotel/url-to-id` | Extract a lowercase hotel UUID from supported `.de`/`.com`/`.at`/`.ch` `hi` or `hr` hotel URL; parsed locally, existence not checked. |
| `holidaycheck_hotel_details` | `GET /v1/holidaycheck/hotel/details` | Source-grounded property content, contact, descriptions, amenities, check-in/out, and provider summary by UUID. No prices or photo gallery. |
| `holidaycheck_hotel_reviews` | `GET /v1/holidaycheck/hotel/reviews` | One review page plus provider aggregate by UUID; `page` starts at 1, `sort` is `most_relevant` or `recent_desc`, 10/page. No language, page-size, or owner-response controls. |

## Accor (ALL)

Covers Sofitel, Fairmont, Novotel, Ibis, and other Accor brands. Search takes `latitude`+`longitude` (+`radius_km`) or a `destination_slug` — get coordinates from `meta_coordinates_lookup` when needed.

| MCP tool | REST | What it does |
|---|---|---|
| `accor_search` | `GET /v1/accor/search` | Properties near coordinates / for a slug, each with its best available offer and `hotel_id`. `radius_km` 1–200 (default 50), `adults` 1–8, `limit` 1–50, `offset` ≥ 0; dates default to today / +1 night. |
| `accor_hotel_url_to_id` | `GET /v1/accor/hotel/url-to-id?url=` | Accor hotel URL → `hotel_id` (+ normalized URL). Parsed locally; existence not checked. |
| `accor_hotel_details` | `GET /v1/accor/hotel/details` | Full property content: contact, descriptions, room catalogue, facilities, media. |
| `accor_hotel_amenities` | `GET /v1/accor/hotel/amenities` | Amenity categories/services with fee + location metadata. |
| `accor_hotel_reviews` | `GET /v1/accor/hotel/reviews` | Guest reviews + hotel responses — capped at 20 total. |
| `accor_hotel_rooms` | `GET /v1/accor/hotel/rooms` | Bookable room offers grouped into types with rate plans and policies. `adults` 1–8. |
| `accor_hotel_photos` | `GET /v1/accor/hotel/photos` | Full photo/video gallery, public URLs at every size. Optional `categories` must come from the documented list (e.g. `BEDROOM`, `POOL`); an unknown one is `invalid_input` listing the valid values. |
| `accor_price_calendar` | `GET /v1/accor/hotel/price-calendar` | Per-date cheapest offer, window up to 60 days; `nights` 1–30, `adults` 1–8, `date_from` not in the past. |

## Radisson

| MCP tool | REST | What it does |
|---|---|---|
| `radisson_search` | `GET /v1/radisson/search` | Search by destination or hotel name → `hotel_id`s (no prices). |
| `radisson_hotel_details` | `GET /v1/radisson/hotel/details` | Identity, description, location, contact, services, main photo. |
| `radisson_hotel_amenities` | `GET /v1/radisson/hotel/amenities` | Services, hotel/location types, tags. |
| `radisson_hotel_reviews` | `GET /v1/radisson/hotel/reviews` | TripAdvisor summary + review sample as published upstream. |
| `radisson_hotel_url_to_id` | `GET /v1/radisson/hotel/url-to-id` | `radissonhotels.com/…/hotels/{slug}` URL → `hotel_id`. |
| `radisson_hotel_rooms` | `GET /v1/radisson/hotel/rooms` | Static room types + media — **no live availability**. |
| `radisson_hotel_photos` | `GET /v1/radisson/hotel/photos` | Full categorized gallery. |
| `radisson_price_calendar` | `GET /v1/radisson/hotel/price-calendar` | Public lowest-price calendar, up to 60 days. |
| `radisson_hotel_rates` | `GET /v1/radisson/hotel/rates` | Live lowest cash rate for one stay, optional member rates. |
| `radisson_hotel_room_rates` | `GET /v1/radisson/hotel/room-rates` | Raw room groups plus `normalized_rates`: single-room cash alternatives and redeemable nightly/stay points. `reward_rate.points` is the first night; `points_total` sums dated quotes. Final redemption cash payable is unverified; inspect status fields and retain raw offers. |

## Marriott Bonvoy

Brand.com search, live room rates and a per-date price calendar, with Bonvoy award pricing. No URL resolver: `marriott_bonvoy_search` returns the `property_id` codes (e.g. `NYCXR`) that `marriott_bonvoy_rooms` and `marriott_bonvoy_price_calendar` take.

| MCP tool | REST | What it does |
|---|---|---|
| `marriott_bonvoy_search` | `GET /v1/marriott/bonvoy/search` | Properties near `latitude`/`longitude` for a stay: `property_id`, brand, rating, distance, lowest cash price, `points_per_night`. 20/page via `offset`; `sort_by` `DISTANCE` or `PRICE`; optional `corporate_code`. Without `corporate_only` a hotel lacking a code rate shows its regular price; `corporate_only=true` (requires `corporate_code`) keeps only hotels with a rate under the code, priced at it. |
| `marriott_bonvoy_rooms` | `GET /v1/marriott/bonvoy/rooms` | Room types and rate plans for one `property_id` and stay, cash and award. **`points` and `per_night` are the check-in night only** — use `points_total` (whole stay, matches marriott.com) or `total` (cash incl. taxes/fees), or sum `nightly_rates` (one `{date, cash, points, free_night}` per night). A room can list several award plans at different prices; key on `rate_plan_code`. `children` is 0–10 (default 0); a positive count requires exactly that many `child_ages` (0–17; repeated REST query parameter, integer list in MCP). Occupancy is per room and `rooms` remains 1–8. The requested total party and ages are applied to cash and award quotes; the response does not add an occupancy echo. Each rate has `source_of_rate` (`MARSHA` or `ACRS`, Marriott's newer reservation system with its own longer plan/room codes): ACRS rates have empty `nightly_rates` and null `per_night`/`points` on multi-night stays, so use `total`/`points_total`. Unknown property → 404 `PROPERTY_NOT_FOUND` (MCP `no_results`). `UPSTREAM_PROPERTY_REJECTED` (MCP `upstream_error`) means Marriott could not price that code right now; retry later (`marriott_bonvoy_price_calendar` may still price it). |
| `marriott_bonvoy_price_calendar` | `GET /v1/marriott/bonvoy/price-calendar` | Lowest rate per check-in date for one `property_id`, `date_from`..`date_to` inclusive (≤ 35 days apart, so ≤ 36 dates), each priced for `nights` (1–9). Every date is listed; `available: false` means no rate (prices null). `per_night` = average nightly, `stay_total` = stay, both before taxes/fees, in the property's own currency (no conversion). `corporate_code` returns ONLY rates under the code (unknown code → all dates unavailable). `use_points=true` → `points_total` for the whole stay, cash null; not combinable with `corporate_code`. Unknown property → 404. |

## Kayak

| MCP tool | REST endpoint | Notes |
|---|---|---|
| `kayak_lookup_destination` | `GET /v1/kayak/destinations/lookup` | City-only suggestions; retain string `city_id`. |
| `kayak_hotel_lookup` | `GET /v1/kayak/hotel/lookup` | Hotel name (add the city) → hotel-only suggestions with string `hotel_id` for reviews; may include vacation-rental units; no URL. |
| `kayak_hotel_reviews` | `GET /v1/kayak/hotel/reviews` | Positive int32 hotel ID; page 1–1000; fixed size 10; source attribution and 0–100 scores. |
| `kayak_buzz_calendar` | `GET /v1/kayak/buzz-calendar` | City ID → LOW/MEDIUM/HIGH relative bands; no numeric rates, currency, or availability guarantee. |
| `kayak_hotel_url_to_id` | `GET /v1/kayak/hotel/url-to-id` | Canonical HTTPS Kayak URL; local parsing does not verify existence. |
| `kayak_hotel_details` | `GET /v1/kayak/hotel/details` | Undated property metadata by canonical URL. |
| `kayak_hotel_photos` | `GET /v1/kayak/hotel/photos` | Property photos and attribution by canonical URL. |
| `kayak_hotel_amenities` | `GET /v1/kayak/hotel/amenities` | Highlighted and categorized amenities by canonical URL. |

Resolve ambiguous cities using country/region. Each successful call costs one quota unit.

## Hilton

Hilton supports undated property discovery, canonical URL resolution, and dated
starting cash rates plus full-points rewards. Search itself returns no prices or
availability. Rooms returns up to one starting cash offer plus standard/premium
reward offers per available room type, not exhaustive cash plans or Points & Money.

| MCP tool | REST | What it does |
|---|---|---|
| `hilton_search` | `GET /v1/hilton/search` | Search by a place query or coordinate pair. Returns a location match and hotel metadata, including a seven-character `hotel_code`; `limit` is 1–150 and defaults to 20. |
| `hilton_hotel_url_to_id` | `GET /v1/hilton/hotel/url-to-id` | Parse a canonical HTTPS Hilton property or booking URL into its uppercase seven-character `hotel_code`. |
| `hilton_rooms` | `GET /v1/hilton/rooms` | Dated room types with one starting cash `rates` offer and full-points standard/premium `reward_rates` for `hotel_code`; future `check_in`/`check_out`, `adults` 1–4 (default 2), `children` 0–6 (default 0), and USD/GBP/EUR currency (default USD). A positive child count requires exactly that many `child_ages` (0–17; repeated REST query parameter, integer list in MCP). `rooms` is 1–9 (default 1), with the same adults and child ages per room; every returned offer supports that many rooms of the same type and rate plan. Mixed types/parties are not combined. The response echoes `children`, `child_ages`, and `rooms`; `price_basis="per_room"` means all cash amounts and points totals are per room, not group totals. `total` is exact upstream cash stay total, not `per_night × nights`. Reward `points` is the check-in night; `points_total` is the stay total with dated `nightly_rates`. Empty rewards means none returned; cash `rates` may be empty for an award-only room and may carry nullable source `name`, `members_only`, and `login_required` fields. No Points & Money. `availability_status` is `available` or `unavailable`; verified unavailable returns success, an explanatory `availability_message`, empty `room_types`, and top-level `total: 0` (one credit). `native_currency` may be null for unavailable results; the message distinguishes no rooms, no rates, no matching starting cash/points offers for the room count, and a property that is not bookable for the stay, without establishing sold-out inventory or closure. Rooms with no qualifying cash offer and no rewards are omitted when other offers remain; unknown availability fails. |

## IHG

InterContinental, Holiday Inn, Crowne Plaza, Kimpton, voco, Hotel Indigo and other IHG brands. Search is by coordinates only (use `meta_coordinates_lookup` for a place name) and returns no prices; rooms keys off the `hotel_code` mnemonic.

| MCP tool | REST | What it does |
|---|---|---|
| `ihg_search` | `GET /v1/ihg/search` | Hotels near `latitude`/`longitude`, nearest first; `radius_miles` 1–100 (default 50), `limit` 1–120 (default 50). Returns `hotel_code`, brand, address, coordinates, photos, review summary. No prices. |
| `ihg_hotel_url_to_id` | `GET /v1/ihg/hotel/url-to-id` | ihg.com hotel URL → uppercase `hotel_code`. Local parse; does not check the hotel exists. |
| `ihg_rooms` | `GET /v1/ihg/rooms` | Dated room types for `hotel_code`: cash `rates` in the hotel's currency and `reward_options` (points-only, then points+cash, cash part always USD). `adults` 1–8, `children` 0–6, `rooms` 1–9. No availability is a successful empty `room_types`; an unknown or inactive `hotel_code` is `no_results` (REST 404, one credit). |

## Wyndham

Wyndham, La Quinta, Ramada, Days Inn, Super 8, Travelodge, Wingate, Microtel and other Wyndham brands. Search is by coordinates only and returns no dated prices; rooms keys off the numeric `property_id`.

| MCP tool | REST | What it does |
|---|---|---|
| `wyndham_search` | `GET /v1/wyndham/search` | Hotels near `latitude`/`longitude`, nearest first; `radius_miles` 1–100 (default 50), `limit` 1–100 (default 50). Returns `property_id`, `brand_code`, address, distance, rating, amenities, URL. |
| `wyndham_hotel_url_to_id` | `GET /v1/wyndham/hotel/url-to-id` | wyndhamhotels.com hotel URL → numeric `property_id`, name, `brand_code`. A Wyndham URL matching no property is `no_results` (REST 404, one credit). |
| `wyndham_rooms` | `GET /v1/wyndham/rooms` | Dated room types for `property_id`: cash, member, points+cash and free-night rates with daily rates and cancellation terms. `adults` 1–8, `children` 0–6, `rooms` 1–9, optional `corporate_code`. No bookable rooms is a successful empty `room_types`. A `property_id` matching no Wyndham property is `no_results` (REST 404 `PROPERTY_NOT_FOUND`, one credit). |

## WeHotel (Jin Jiang)

Jin Jiang, Metropolo, Campanile, Golden Tulip, Lavande, Vienna, 7 Days, and other WeHotel brands. Search takes a WeHotel city code (e.g. `AR04567` for Shanghai) plus stay dates; everything else keys off the `property_id` a search row or URL resolution returns.

| MCP tool | REST | What it does |
|---|---|---|
| `bestwe_search_hotels` | `GET /v1/bestwe/search` | Dated city search → properties with lowest advertised nightly price and `property_id`. Optional lat/lng center; `sort`: `recommended`/`distance`/`price_asc`/`price_desc`; ≤20/page. |
| `bestwe_hotel_url_to_id` | `GET /v1/bestwe/hotel/url-to-id` | Canonical `hotel.bestwehotel.com` HotelDetail URL → `property_id`. |
| `bestwe_hotel_details` | `GET /v1/bestwe/hotel/details` | Property content: policies, photos, facilities, room metadata. |
| `bestwe_hotel_reviews` | `GET /v1/bestwe/hotel/reviews` | Paginated guest reviews with scores, photos, tags, and hotel replies (≤20/page). |
| `bestwe_hotel_rooms` | `GET /v1/bestwe/hotel/rooms` | Dated room types with public and member rates and cancellation rules. |

## MakeMyTrip India

Use a MakeMyTrip city code and dated stay for search. Search returns the numeric `hotel_id` for details and reviews. Prices are INR listing prices; prefer the tax-and-fee-inclusive amount when the response provides it. Use hotel rates for dated room rate plans and their nightly prices; unknown prices remain null.

| MCP tool | REST | What it does |
|---|---|---|
| `makemytrip_search_hotels` | `GET /v1/makemytrip/search` | Dated India city search. Takes `city_code`, future check-in/check-out, adults, one room, optional child ages, limit, and an opaque cursor. Reuse a cursor only with identical search inputs and limit. |
| `makemytrip_get_hotel_details` | `GET /v1/makemytrip/hotel/details` | Hotel description, amenities, location, and public photos by numeric `hotel_id` and stay. An unknown `hotel_id` is `no_results` (REST 404 `HOTEL_NOT_FOUND`, one credit). |
| `makemytrip_get_hotel_rates` | `GET /v1/makemytrip/hotel/rates` | Dated room rate plans and nightly INR prices before taxes, taxes and fees, and including taxes. Same inputs, limits and unknown-`hotel_id` result as details. |
| `makemytrip_get_hotel_reviews` | `GET /v1/makemytrip/hotel/reviews` | Reviews by numeric `hotel_id`; start with `next_ota=MMT` and continue only while `source_changed` is false and `next_start` is present. |

## OpenTable

Restaurant data. Search is coordinate-based — resolve place names with `meta_coordinates_lookup` first. `time` is 24-hour `HH:MM`; `9:30` is accepted as `09:30`.

| MCP tool | REST | What it does |
|---|---|---|
| `opentable_search_restaurants` | `GET /v1/opentable/search` | Restaurants near lat/lng for a date/time/party size. Page with `offset` (+`limit`) until `offset + limit >= total`. |
| `opentable_restaurant_url_to_id` | `GET /v1/opentable/restaurant/url-to-id` | `/r/{slug}` URL → numeric `restaurant_id` (reads the live page — a few seconds uncached, then cached). |
| `opentable_restaurant_details` | `GET /v1/opentable/restaurants/{restaurant_id}` | Full normalized profile: identity, hours, photos, feature flags. |
| `opentable_restaurant_menu` | `GET /v1/opentable/restaurant/menu` | Every published structured menu with items and prices. |
| `opentable_restaurant_reviews` | `GET /v1/opentable/restaurant/reviews` | Paginated reviews (≤25/page), `newest`/`highest`/`lowest`. |
| `opentable_restaurant_availability` | `GET /v1/opentable/restaurants/{restaurant_id}/availability` | Is one exact time bookable for date + party size. |
| `opentable_restaurant_availability_slots` | `GET /v1/opentable/restaurants/{restaurant_id}/availability/slots` | Nearby bookable `HH:MM` slots around a preferred time. |
| `opentable_private_dining_restaurants` | `GET /v1/opentable/private-dining` | Private-dining venues near lat/lng with capacity and the venue's private-dining page (the event contact's name/phone/email are REST-only); `with_facets=true` reveals cuisine UUID filters. Page with `offset` (+`limit`) until `offset + limit >= total`. `min_capacity` scans 250 venues per call (`total` counts the matches among them); after the last `offset` page, if `capacity_filter_truncated`, call again with `scan_offset=next_scan_offset` and `offset=0`. |

## Agoda

| MCP tool | REST | What it does |
|---|---|---|
| `agoda_search_hotels` | `GET /v1/agoda/search` | Dated city_id search (REST alternatively accepts a strict Agoda search URL). Required check_in/check_out, optional occupancy/child ages/currency/page; fixed page_size 10 may return extra cards. Source nightly/stay totals; no inferred has_more. |
| `agoda_hotel_details` | `GET /v1/agoda/hotel/details?hotel_id=` | Date-free source address, metadata, description, available amenities, photos and useful_information: nullable number_of_rooms (declared total, not availability), year_opened (not construction), check-in/out text and groups [{name,items:[{label,value}]}]. Street can be null. ID 1–2147483647; explicit is_obfuscated masks full/street/coordinates. Resolve name/URL first. Collections not exhaustive; missing hotel is no_results. |
| `agoda_hotel_lookup` | `GET /v1/agoda/hotel/lookup?query=` | Hotel-name suggestions, optionally including location. Query 2–200 trimmed characters, no controls; select a candidate hotel_id. No pagination, prices, availability, or exhaustive-match guarantee. |
| `agoda_hotel_url_to_id` | `GET /v1/agoda/hotel/url-to-id` | Agoda hotel URL → numeric `hotel_id`. Costs one quota unit — cache the id. Use hotel_lookup for names. |
| `agoda_hotel_prices` | `GET /v1/agoda/hotel/prices` | MCP `children_ages`: JSON integer array, up to nine ages 0–17; REST: CSV. Explicit ages override legacy `children` (default age 8); omitted/blank REST retains count, MCP `[]` means no children. Effective occupancy is echoed in `search`. Live dated room availability, lowest whole-stay price, per-night/stay tax breakdowns, breakfast, cancellation, and inventory. A sold-out stay is a successful empty result. |
| `agoda_hotel_reviews` | `GET /v1/agoda/hotel/reviews/{hotel_id}` | Agoda's own guest reviews only (partner-site reviews such as Booking.com excluded). Up to 20 per page; `sorting`: `7` recent (default), `6` highest, `5` lowest. |
| `agoda_hotel_review_comments` | `GET /v1/agoda/hotel/reviews/{hotel_id}/comments` | Same Agoda-only reviews and shape as `agoda_hotel_reviews`; kept for compatibility. |

`pagination.total_count` is the Agoda-only total; a hotel with none returns `reviews: []` with zeros (REST 200, not `no_results`), while a page Agoda keeps blocking is `upstream_error` (REST 502). English-language reviews come first, then other languages, each group in the requested order, so for a complete date range page until `has_more` is false.

Agoda review responses include nullable `owner_response` objects with nullable `text`, `published_date`, and `author` strings. Review `title`/`comment` are the reviewer's original text in nullable `language`; `translation` is null or Agoda's machine translation with nullable `language`, `title`, and `comment`. Reply dates retain source formatting. `review_score` is Agoda's own guest score (`overall`, `score_text`, `review_count`), never a page average; `review_count` also counts rating-only stays, so it exceeds `total_count`. Missing scores can be `{}` or null, including review comments.

## Trip.com

| MCP tool | REST | What it does |
|---|---|---|
| `tripcom_search_hotels` | `GET /v1/tripcom/hotels/search` | Positive Trip.com `city_id` and required `check_in`/`check_out`; USD default, adults 2/rooms 1 (1–6), limit 10 (1–20). Optional `hotel_name` (trimmed 1–200 characters, no control characters) requests a native name keyword within the required city/stay; returned `hotel_name` is normalized or null. First page only, no children. Nullable `price`: displayed advertised amount has unspecified tax inclusion; use source `total_amount` with its label and `notes` for local charges, never multiply rounded display prices. Returned hotel IDs feed reviews.  Selected-room names/beds/displayed guests/labels and hotel-card context are source descriptions, not policy or capacity guarantees. Crossed-out prices are source values. |
| `tripcom_hotel_reviews` | `GET /v1/tripcom/hotel/reviews/{hotel_id}` | Paginated reviews (`page_size` 1–50). Per-review `source`: `tripcom`, `ctrip`, `expedia`, `hotelscom`, `tripadvisor`, or `unknown`. Aggregate Expedia ratings do not prove row provenance. `total_reviews` is the hotel aggregate; `pageable_reviews` mirrors `totalCountForPage` for the current feed and does not promise all aggregate rows are retrievable. A positive aggregate with zero pageable rows, or a later out-of-range page, returns an empty successful page. Missing or malformed upstream payloads return an upstream error, not an empty success. |

## Ctrip

| MCP tool | REST | What it does |
|---|---|---|
| `ctrip_lookup_destination` | `GET /v1/ctrip/destinations/lookup?query=` | City or exact place (English or Chinese, 2–100 chars) → Ctrip `city_id`; optional `country`, `limit` 1–15. REST 409 (ambiguous) and 422 (region) are MCP `invalid_input` with `suggestions` (and `candidate_count` / `destination`), not billed. |
| `ctrip_search_hotels` | `GET /v1/ctrip/hotels/search?city_id=` | First page only, `limit` 1–13. Optional paired dates (1–30 nights); default one night two weeks out. |
| `ctrip_hotel_url_to_id` | `GET /v1/ctrip/hotel/extract-id?url=` | Local parse of a ctrip.com hotel URL → `hotel_id` and canonical URL. |
| `ctrip_hotel_details` | `GET /v1/ctrip/hotel/details/{hotel_id}` | Content, ratings/subratings, amenities, policies, photos. Unknown hotel is `no_results`. |
| `ctrip_hotel_rooms` | `GET /v1/ctrip/hotel/rooms/{hotel_id}` | Room types, availability and advertised lowest price (CNY). Per-rate-plan prices are login-gated (null). adults/rooms 1–8, up to 8 child ages 0–17. Slow; busy → `rate_limited` + `retry_after` (REST 503). |
| `ctrip_hotel_reviews` | `GET /v1/ctrip/hotel/reviews/{hotel_id}` | Up to 10 first-page reviews (`page_size` 1–10). No reviews → `no_results` (REST 404). |

Ctrip destination lookup: `GET /v1/ctrip/destinations/lookup?query=Hangzhou&country=China`. The optional `country` is an exact English or localized country name. Ambiguous cities return 409 with candidates; regions return 422 with typed municipality suggestions. Supply `country` to help resolve a place within the intended country. Parent-place matches require the original name after case, accent, punctuation and spacing normalization, plus an explicit matching country; similar hotel names and wrong-country places are not substitutes. Exact supported places can return their containing Ctrip search city with `resolution=parent_city`; `name`/`city_id` describe that search city, not necessarily a legal municipality. `matched_place_name`, `matched_place_type`, and nullable `matched_place_id` preserve the matched place on the result and suggestions. Direct city matches, including verified full native aliases such as Sevilla/Seville, take priority over place-parent matches and use `resolution=city` with null matched-place fields. Short-name hierarchy ambiguity stays 409: use the full `Castellón de la Plana` name for city 41132 rather than treating `Castellón` as an unambiguous municipality. Exact cities take precedence over same-name provinces; province errors carry `region_type=province`, `destination_id`, and null `city_id`. Conflicting parent cities remain 409; hotel-only or unmatched names remain 404. Select a verified city ID before hotel search; lowering `limit` does not force a match. `country_en` is the provider-supplied English country name or null on the selected city and suggestions. A 503 `LOOKUP_CAPACITY_EXCEEDED` includes `Retry-After`; wait before retrying. Per-user rate limits remain 429.

## Meta

| MCP tool | REST | What it does |
|---|---|---|
| `meta_coordinates_lookup` | `GET /v1/meta/coordinates-lookup` | Place name → candidate locations with `latitude`/`longitude`, type, country. Feeds OpenTable and Accor search. |
| `meta_search` | `GET /v1/meta/search?hotel_name=&location=` | One hotel's links across booking sites (`booking_com`, `agoda`, `expedia`, `hotels_com`, `tripadvisor`, `kayak`, `priceline`, `marriott`, `hilton`, `ihg`, `hyatt`) and `official_website`; missing sites are null. Add `location` for accuracy. No results is 404 NO_RESULTS (MCP `no_results`). |
| `meta_match` | `GET /v1/meta/match?name=&platform=` | Hotel name → canonical hotel page on one platform (`booking`, `agoda`, `tripadvisor`, `expedia`, `priceline`, `tripcom`, `kayak`); a Kayak URL ends in `.<hotel_id>.ksp`. No result or no matching page is 404 NO_RESULTS/NO_MATCH (MCP `no_results`). |

## Display (ChatGPT hotel cards)

| MCP tool | REST | What it does |
|---|---|---|
| `show_hotels` | — | Renders hotels you already fetched as visual cards + compare view in MCP Apps clients (ChatGPT). Pass name, photo_url, price/currency/price_per, rating/rating_max, review_count, address, url, provider. Fetches nothing; not billed. |

---

## URL vs ID — which to pass

- **ID always wins** when you have one: no resolution step, no extra latency or quota.
- Booking, Airbnb, and TripAdvisor single-item tools accept `url` directly. Airbnb and TripAdvisor URL parsing is instant; **Booking URL resolution takes 5–40 s**.
- Radisson, OpenTable, Agoda, and WeHotel keep resolution explicit: call their `*_url_to_id` tool once, then use the id everywhere. HolidayCheck also supports hotel-name search, which returns UUIDs directly; its URL resolver remains local and makes no hotel-existence request. Agoda's resolver costs a quota unit.
- Cache every resolved id for the rest of the session — they're stable.

## Quota, billing, and errors

- Billable: every successful data `tools/call` / REST data request, and `no_results` (REST 404) — one unit each. Not billed: the other MCP errors below, requests rejected before the tool runs, MCP housekeeping (`initialize`, `tools/list`), the `show_hotels` display tool, and unknown tool names.
- REST errors: RFC 7807 `application/problem+json`; only 2xx bodies are data.
- MCP structured errors and how to react:

| Error | Meaning | Reaction |
|---|---|---|
| `invalid_input` | Missing/bad parameter (`field` says which) | Fix the call, don't retry as-is |
| `url_resolution_failed` | URL didn't yield an id; may carry `outcome`: `not_found`, `unavailable` or `overloaded` | `not_found`: check the URL or ask the user; otherwise retry shortly or pass the id |
| `upstream_error` | The platform errored, or the tool failed unexpectedly (generic message) | Retry once after a few seconds |
| `no_results` | Valid query, nothing matched | Report honestly; loosen the query |
| `rate_limited` | Temporarily overloaded | Back off `retry_after` seconds when present, retry once or twice |

Rejected before the tool runs — a JSON-RPC `error` envelope, not a tool result:

- Missing or invalid key: HTTP 401, code `-32001`. Blocked account: 403, `-32001`.
- Quota exhausted: HTTP 402, `-32001` with a readable message, `error.data.code` and an upgrade link in `error.data.cta` (free plan or overdue subscription), or HTTP 429, `-32001` with `error.data.code: "quota_exceeded"`, `reset_at` and a `Retry-After` header (paid plan). Stop; tell the user when it resets or suggest upgrading.
- Request rate exceeded: HTTP 429, code `-32002`, `error.data.retry_after` and `Retry-After`. Wait, then retry.

## Connecting an MCP client

Full guide with screenshots and troubleshooting: https://stayapi.com/docs/mcp. Replace `YOUR_API_KEY` interactively — never write the key into a file you might commit.

**Claude (web, desktop, mobile)** — no key: **Settings → Connectors → Add custom connector**, URL `https://api.stayapi.com/mcp`, then **Connect**, sign in to StayAPI, and **Allow**. The connector signs in with OAuth and syncs across Claude apps; the user revokes it under Connected apps on https://stayapi.com/user/mcp.

**Claude Code** (note: `--header` must come after the name and URL; open a new session afterwards):

```bash
claude mcp add --scope user --transport http stayapi https://api.stayapi.com/mcp --header "X-API-Key: YOUR_API_KEY"
```

**Cursor** — `~/.cursor/mcp.json`, then restart Cursor:

```json
{
  "mcpServers": {
    "stayapi": {
      "type": "http",
      "url": "https://api.stayapi.com/mcp",
      "headers": { "X-API-Key": "YOUR_API_KEY" }
    }
  }
}
```

**Claude Desktop, key-based alternative** — `claude_desktop_config.json` (macOS: `~/Library/Application Support/Claude/`; Windows: `%APPDATA%\Claude\`), then fully quit (⌘Q) and relaunch. The no-space `X-API-Key:YOUR_API_KEY` form is deliberate — Claude Desktop re-tokenizes args containing spaces, and `mcp-remote` is pinned because unpinned builds throw `Unexpected content type: null`:

```json
{
  "mcpServers": {
    "stayapi": {
      "command": "npx",
      "args": ["-y", "mcp-remote@0.1.18", "https://api.stayapi.com/mcp", "--header", "X-API-Key:YOUR_API_KEY"]
    }
  }
}
```

ChatGPT works in developer mode (web, paid plans): chatgpt.com/plugins → **+** → **Create MCP app** → URL `https://api.stayapi.com/mcp`, auth OAuth (leave client ID/secret blank) → approve on stayapi.com → install from personal plugins → use with @StayAPI. Batched JSON-RPC requests are rejected — one tool call at a time.

## Expedia

| MCP tool | REST | What it does |
|---|---|---|
| `expedia_lookup_destination` | `GET /v1/expedia/destinations/lookup?query=` | Destination suggestions with numeric-string region IDs. |
| `expedia_hotel_lookup` | `GET /v1/expedia/hotel/lookup?query=&region_id=` | Dateless HOTEL name suggestions in region context; property IDs compose with reviews/rates. Verified no matches return HTTP 200, `properties: []`, `count: 0`; upstream failures remain errors. |
| `expedia_search_hotels` | `GET /v1/expedia/search?region_id=&check_in=&check_out=` | Dated primary cards. Required ordered dates, adults 1–8, offset 0–1000, limit 1–10; currency USD, EUR, GBP, AUD, CAD, JPY, THB, SGD, HKD, INR, NZD, BRL, MXN, CHF, DKK, NOK, SEK, KRW, MYR, IDR, PHP, SAR, TWD, VND, AED, PEN, CLP, COP, EGP, ARS, CNY, ISK and ZAR (USD default). Quotes use corresponding Expedia markets; prices/inventory/text language can differ, and verified regional canonical URLs are returned. Other currencies return 400. Each card has nullable `price`: `total` (whole stay, taxes/fees included), `currency`, nullable `per_night` (tax inclusion follows the market and presentation) and `total_before_discount`. Lead search price, not a bookable offer; use rates for offers. Optional filters: `stars=4,5` (1–5), `min_guest_rating` 7/8/9, `sort` recommended/price_low_to_high/price_high_to_low/star_rating/guest_rating, `free_cancellation=true`, `amenities` pool,free_parking,free_breakfast,pets (all must match); echoed in the response, resend them with `next_offset`. With free_cancellation/amenities the price is the matching (refundable/breakfast) rate. |
| `expedia_hotel_details` | `GET /v1/expedia/hotel/details?property_id=` | Undated verified identity and available metadata. The numeric Expedia property URL may redirect. No dates, prices, or availability. Additional nullable metadata: address.region, telephone, image, property_type, room_count, check_in_time/check_out_time and identity-verified structured_data (original property JSON-LD). Independently confirmed missing properties return 404 NOT_FOUND (MCP `no_results`); empty metadata alone or uncertain upstream failures remain 502. |
| `expedia_hotel_reviews` | `GET /v1/expedia/hotel/reviews?property_id=` | Guest reviews, `page` from 0, `per_page` 1–5. `sort`: `recommended` (default), `recent_desc`/`most_recent` (newest first — use for date-range backfill, stop at your cutoff), `score_desc`, `score_asc`, `most_relevant`. Ratings are raw strings like "10/10 Excellent". No reviews on page 0 is 404 NO_REVIEWS (MCP `no_results`). |
| `expedia_hotel_rates` | `GET /v1/expedia/hotel/rates?property_id=&check_in=&check_out=` | Live room offers. Per-plan `is_member_rate=true` flags conditional member pricing; null means unknown. `requires_sign_in` remains null without confirmed evidence; do not equate membership with sign-in. `total_price_amount` is the explicit displayed stay total (possibly rounded); `reservation_amount` can exclude mandatory property-collected charges and is not necessarily due now. `total_with_taxes_and_fees` is its deprecated alias, not an all-charges guarantee. Nightly fields remain null if not separately shown; never infer them from stay totals. MCP `children_ages` is a JSON integer array; REST uses comma-separated ages. Both accept up to six ages from 0–17; omit or use an empty MCP array for adults-only rates. `property_id` is ASCII digits without a leading zero (also on details/reviews). Adults 1–10, ordered nonpast YYYY-MM-DD dates. Currency supports USD, EUR, GBP, AUD, CAD, JPY, THB, SGD, HKD, INR, NZD, BRL, MXN, CHF, DKK, NOK, SEK, KRW, MYR, IDR, PHP, SAR, TWD, VND, AED, PEN, CLP, COP, EGP, ARS, CNY, ISK and ZAR (USD default) using corresponding Expedia market quotes; other codes are invalid input. Mismatched quote currencies fail rather than relabel prices. Finite nonnegative priced available inventory or explicit sold-out empties are valid; malformed or contradictory availability is a nonchargeable upstream error. |

## Vrbo

| MCP tool | REST | What it does |
|---|---|---|
| `vrbo_lookup_destination` | `GET /v1/vrbo/destinations/lookup?query=` | Native destination region IDs. |
| `vrbo_search_listings` | `GET /v1/vrbo/search?region_id=&check_in=&check_out=` | Dated discovery; same date/adult/page bounds as Expedia, but USD-only. Internal `property_id` is for reviews and rates; public `listing_id` (possibly ending in `ha`) is for URLs only. |
| `vrbo_listing_reviews` | `GET /v1/vrbo/listing/reviews/{property_id}` | Reviews by internal `property_id` (never the number in a public URL); `page_size` 1–20, `sort_by` recommended/newest/highest/lowest. Not found or no reviews → `no_results`. |
| `vrbo_listing_url_to_id` | `GET /v1/vrbo/listing/extract-id?url=` | Listing URL → internal `property_id`. Reads the listing page (up to ~30 s); cache the result. No ID in the page → `no_results`. |
| `expedia_hotel_rates` | `GET /v1/expedia/hotel/rates?property_id=&check_in=&check_out=` | Vrbo listing prices: pass the internal `property_id` (from search or `/v1/vrbo/listing/extract-id`). Same contract as Expedia rates. Quote the rate plan's total price — it can include rental fees, so never compute nightly × nights. |

For both providers, search responses (and Expedia property-name lookup) report `availability_verified: false`; destination suggestions do not carry that field. Continue only using `next_offset`/`next_limit`, never infer completeness from count. Expedia review items include nullable `owner_response` objects (`text`, `published_date`, `author`, all nullable strings); only the first management reply is returned and its date retains source formatting. Native Vrbo property-name lookup is not available; do not substitute a search engine or fabricate a resolver. `expedia_hotel_rates` also prices Vrbo internal `property_id`s.

### Booking family rates and labels

`booking_hotel_rooms` and `booking_search_hotels` accept `children` (0–10) and
`children_ages` (comma-separated ages 0–17, exactly one per child). Use
`children=1, children_ages="8"` for a child aged eight. Zero children needs no ages.
Price objects return string `labels` (empty when absent), nullable numeric
`genius_discount_pct`, and boolean `is_mobile_rate`. These describe explicit
anonymous rate markers, never hotel Genius eligibility or sign-in-only offers.
Rooms retain `genius_discount_percentage` and `price.discount_name`.
`rates[].fits_requested_occupancy` is true only when one rate fits the entire
requested party; false/null alternatives must not be used as a full-family quote.
For a successful family price response without a verified fit, keep rows but
expect null summary monetary fields and `tax_breakdown: []`; it is not sold out.
REST prices has the same occupancy and labels contract; its summary is per-room,
not a combined multi-room reservation total. See the public Booking endpoint documentation at https://stayapi.com/docs/endpoints/booking-hotel-rooms.


### Booking point-of-sale options

`booking_search_hotels` and `booking_hotel_rooms` accept optional ISO `market` (ES: es/EUR; US: en-us/USD), `language` (two letters with an optional two-letter region, e.g. `en-us`, `pt-br`; anything else is rejected), and `currency`. Explicit display overrides win. Legacy `country_market` retains en-us/USD defaults and must match `market` if both are supplied. Other configured defaults and fallback are documented in the Booking endpoint reference. Compare identical occupancy, stay, currency and room/rate; tax-inclusive versus tax-exclusive headlines are not discounts. `effective_market` reports requested_country, nullable targeted_country, language, currency, country_verified=false and verified_country=null. Targeting is best-effort, not verified geography.

For Agoda review comments, absent scores serialize as `review_score: null` in REST; the MCP comments result may omit `review_score`. Never infer it from a page.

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

## Hyatt

| MCP tool | REST | What it does |
|---|---|---|
| `hyatt_hotel_url_to_id` | `GET /v1/hyatt/hotel/url-to-id?url=` | Supported canonical HTTPS Hyatt URL → lowercase five-character `hotel_code`, normalized URL, `existence_verified: false`. Does not verify property existence. |
| `hyatt_hotel_rooms` | `GET /v1/hyatt/rooms` | Dated room offers for `hotel_code`, `check_in`, `check_out`, adults 1–9, rooms 1–2, children 0–4 with one age 0–17 each. Optional `rate_mode` is `standard` (default) or `awards`; the latter returns quoted offers from the selected response, and the response echoes the mode. Identical occupancy per room; stay 1–30 nights, arrival today or later UTC. |
| `hyatt_hotel_points_calendar` | `GET /v1/hyatt/points-calendar` | One-room points calendar. Required inclusive `start_date`/`end_date` covers 1–31 arrival dates; `nights` 1–30 (default 1), adults 1–9 (default 1), children 0–4 with exact ages; optional `room_category` `STANDARD_ROOM` (default), `CLUB`, `STANDARD_SUITE` or `PREMIUM_SUITE` (echoed; a hotel without it returns every date unavailable). Each day has availability, dated nightly points, their per-room sum, and first-night-only point/tier fields. No cash or P+C. |

REST `child_ages` is repeated; MCP uses an integer array. Cash and points totals are per room. Null cash/tax/points values are unknown, not zero; never reconstruct stay points from nightly points. Awards mode retains award-only rooms and returns quoted offers from the selected response; `cash_available` describes any returned cash offer. Exact verified empty awards results are successful; cash-only or ambiguous awards responses remain Hyatt request failures. The calendar is a points-only LOS result for the requested room category: `points_total` is the sum of its dated nightly points, while `points`/`points_level` describe the first night only. Category flags and calendar rows are scoped to the selected request, not exhaustive inventory. Limited capacity: honor REST 503 `Retry-After` or MCP `rate_limited.retry_after`. Successful extraction, room results, or calendar results cost one credit; invalid-input/provider failures do not.

Hyatt rooms beta returns fresh offers for each requested search; returned category flags do not guarantee exhaustive award inventory.
