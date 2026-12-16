---
name: routeanyday-travel
version: 1.2.0
description: Search real-time worldwide flights, hotels, and local attractions/tours and retrieve verified partner booking links using RouteAnyDay MCP (https://routeanyday.com/mcp) or REST API (https://routeanyday.com/v1/*). Use whenever the user asks to find flights, compare airfare, search hotels/stays, plan a trip budget, discover things to do/tours/museums/local sights, or get booking links for travel.
---

# RouteAnyDay Travel Search Skill

Use RouteAnyDay to search live worldwide **flights**, **hotels**, and **local attractions** and return verified booking links. Works via **MCP** (preferred) or **REST API** (no API key required).

## Endpoints

- **MCP (Streamable HTTP):** `https://routeanyday.com/mcp` (for ChatGPT use `https://routeanyday.com/mcp?link_mode=direct`)
- **REST API Base:** `https://routeanyday.com/v1`
- **OpenAPI 3.1 Spec:** `https://routeanyday.com/v1/openapi.json`

## Workflow

1. **Clarify missing requirements and preferences before searching:**
   - **Flights:** origin, destination, departure date (`YYYY-MM-DD`; return date optional for one-way), passengers (`adults`, `children`, `infants`), plus optional `cabin`, `max_stops` (`0` for nonstop only), `include_airlines` / `exclude_airlines` (2-letter IATA codes like `["VJ", "FD"]`, airline names like `["VietJet Air"]`, or alliances `STAR_ALLIANCE`/`SKYTEAM`/`ONEWORLD` on default search). Pass `deep_search: true` (~10–20s, compact default `limit=10`) when the user asks for the lowest budget/low-cost carrier fares (e.g. VietJet, mixed-carrier combos) or wants both outbound and return flight times immediately in one call.
   - **Hotels & Stays:** destination city (`location`), specific `hotel_name`, or `lat`/`lng`; optional `property_type` (`"hotel"` default, `"vacation_rental"` for apartments/villas/Vrbo, or `"airbnb"` for live Airbnb listings); `check_in`, `check_out`, `adults`, and **exact `child_ages` / `infant_ages`** whenever children or infants are traveling (never guess ages). Pass optional `area` (e.g. `"city center"`, `"near beach"`, `"by the river"`, `"near airport"`), `preferences` (e.g. `["sea view", "pool", "breakfast included"]`), `min_price`/`max_price` (full-stay budget), or `stars` (`[4, 5]`) whenever the user mentions them; if the request is very broad, optionally ask briefly about preferred area and budget *or* star tier without interrogating the user for every filter.
   - **Attractions & Tours:** city or coordinates; whenever trip dates are known (e.g. alongside flights or hotels), always pass `date_from` and `date_to` (`YYYY-MM-DD`) so seasonal or unavailable tours are filtered out; pass `guests` (`adults`, `children`, `child_ages`) when traveling with children (automatically filters out adults-only tours), plus optional `query`, `categories` (`museum`, `tour`, `guided`, `day_trip`, `tickets`, `food`, `outdoor`, `cruise`, `cultural`, `hop_on_hop_off`, `sight`), `scope` (`"in_city"` vs `"outside_city"`), `guided`, `guide_language`, `group_type` (`"private"` / `"small_group"`), `transfer_included`, `skip_the_line`, `free_cancellation`, `instant_confirmation`, `min_price`/`max_price`, `min_rating`, and `max_duration_minutes`.
   - **Market & currency alignment:** Whenever the user's country/region is known or can be inferred (from profile, currency, language, or departure city, e.g. `US`, `GB`, `DE`, `FR`, `ES`, `JP`, `TH`, `RU`), proactively pass `market` (2-letter ISO code) and matching `currency` across `search_flights`, `search_hotels`, and `search_attractions` so regional taxes, POS fares, and checkout links align with what the user sees. Otherwise default `currency` to `USD`.

2. **Resolve locations when ambiguous:**
   - Call `search_places` (or `GET /v1/places?q=...`) to get exact IATA/city IDs and coordinates.

3. **Search verticals in parallel:**
   - If the user asks for a full trip (flight + hotel + things to do), invoke `search_flights`, `search_hotels`, and `search_attractions` **in parallel** in a single turn.
   - Use compact `limit` (e.g., `8`–`10`) and appropriate `sort` (`relevance`, `price`, `duration`, `stops`, `rating`).
   - For hotels, if the user asks for more options beyond the first page, pass `cursor` set to the `next_cursor` returned by the previous `search_hotels` call to fetch the next ~20 properties.

4. **Provide verified booking links (`booking_url` or `get_booking_link`):**
   - Every bookable flight, hotel, and tour result includes a clean `booking_url` (`https://routeanyday.com/go/{offer_id}`) that resolves straight to the best verified partner checkout when clicked — you can link directly to `booking_url` verbatim.
   - When the user wants to compare exact prices across multiple sellers (e.g. Booking.com vs Agoda vs Expedia, or airline vs Kiwi.com), call `get_booking_link(offer_id)` (or `POST /v1/booking-links`) for the top 1–3 shortlisted `offer_id`s.
   - Do **not** call `get_booking_link` for every item in a 20-item search list, and **never** invent or guess raw merchant URLs yourself.

## Strict Accuracy & Link Rules

- **Copy URLs verbatim:** Never strip, shorten, re-encode, or modify path or query parameters of returned booking URLs.
- **Only present ready links:** Only links with `status: "ready"` and a non-empty `url` are usable booking links. Never invent fallback URLs.
- **Respect `link_scope`:**
  - `exact_offer`: links directly to that verified seller quote — attach each quote's price to its own `seller` and `room_name`/`occupancy`.
  - `search_results`: pre-filled partner search page for the same route/city/dates — present it as "Search these dates on `<seller>`" rather than claiming it locks an exact fare.
  - `brand_general`: general partner page for that vertical.
- **Respect `price_scope` and `observed_at`:**
  - `single_adult_cached` (e.g., Aviasales 48h cache) is a single-adult historical benchmark — **never** multiply it into a family total or claim it is a live guaranteed fare.
  - Do not claim a hotel room fits a family if `occupancy` is `unconfirmed`.
- **Never book or pay** on behalf of the user — hand off the verified booking link so the user completes checkout on the partner site.

## REST Fallback (When MCP Is Not Connected)

If MCP tools are unavailable in your harness, call the REST API directly via HTTP/`curl`:

```bash
# 1. Resolve place
curl -s "https://routeanyday.com/v1/places?q=Barcelona"

# 2. Search flights (one-way or round-trip)
curl -s -X POST "https://routeanyday.com/v1/flights/search" \
  -H "Content-Type: application/json" \
  -d '{"origin":"LON","destination":"BCN","departure_date":"2027-06-10","return_date":"2027-06-14","passengers":{"adults":1},"currency":"USD","limit":8}'

# 3. Search hotels (with optional area, preferences, stars, budget)
curl -s -X POST "https://routeanyday.com/v1/hotels/search" \
  -H "Content-Type: application/json" \
  -d '{"location":"BCN","area":"near beach","preferences":["sea view","pool"],"stars":[4,5],"max_price":1200,"check_in":"2027-06-10","check_out":"2027-06-14","guests":{"adults":2},"currency":"USD","limit":10}'

# 4. Search local attractions
curl -s -X POST "https://routeanyday.com/v1/attractions/search" \
  -H "Content-Type: application/json" \
  -d '{"location":"BCN","currency":"USD","limit":10}'

# 5. Get verified booking links for shortlisted offer_id
curl -s -X POST "https://routeanyday.com/v1/booking-links" \
  -H "Content-Type: application/json" \
  -d '{"offer_id":"<offer_id>"}'
```

## Presenting Results

- **Rich Visual Widget (when supported by the host):** If your agent environment supports rendering inline interactive HTML widgets directly in chat (such as Antigravity `generative_ui` `<agent-embed>` or Claude HTML Artifacts), render the top 4–6 shortlisted flights, hotels/Airbnb stays, or attractions as a clean, theme-adaptive inline HTML widget with:
  - Two separate compact segmented toggles (never 4 mixed pills): one filter toggle (`All` | `Direct` for flights; `All` | `Top rated` | `Free cancel` for hotels) and one sort toggle (`Cheapest` | `Fastest` for flights; `Cheapest` | `Best rated` for hotels & attractions). **Important:** include the deduplicated union of the top 4–5 **Cheapest** AND top 4–5 **Fastest** (flights) or **Best rated** (hotels & attractions) from the full search output in the widget's data array, and render the top 4–5 for the active tab — so switching tabs surfaces genuinely different best options instead of merely reordering the cheapest 5.
  - **Card layout & alignment:** Render each option as a soft rounded card (`space-y-2`, no harsh horizontal divider lines between cards) with a fixed CSS grid so every column aligns vertically across all cards and the right-hand price + **`Book →`** CTA stays anchored on the right even in narrow chat panes (~520px).
  - **Flights:** Show short date labels with direction arrows and the leg's airline directly underneath each date (`↗ Feb 20` / `Turkish Airlines`, `↙ Feb 28` / `Turkish Airlines` — never `OUT`/`RET`), aligned departure/arrival clocks with IATA codes and a reserved `+1d` next-day arrival slot, total leg duration (including layovers), route line with green `Direct` or hollow stop dots + amber layover summary (`1 stop · IST (2h 10m)` / `2 stops · SAW, AUH`), an expandable **`Stops ▾`** vertical segment timeline (departure/duration/arrival stacked in the left time column, `○ │ ●` rail, airport + calm date always in the middle column without yellow highlights, airline + flight number on the right, and a single bottom footer with `Total · ...` on the left and `All times are local to each airport` on the right), shared ticket-level baggage badges written out cleanly (with bag counts/kg when present, e.g. `✓ Carry-on (7 kg)`, `✓ 1× checked bag (23 kg)`, `✓ Carry-on included`, or `Personal item only` when neither is included), total price, and a direct clickable **`Book →`** button pointing verbatim to `booking_url`. Do not display internal data-provider names (like `Kiwi.com` or `Klook`) as card badges.
  - **Hotels/Airbnb & Attractions:** Show name, stars/rating/reviews (make the rating clickable to `reviews_url` when present), free cancellation badge (when true), nightly + total price, and a clickable **`View deal →`** / **`Tickets →`** button pointing to `booking_url`.
  - **Inline UI attribution:** When rendering `/go/` links (`booking_url` or `reviews_url`) inside an inline HTML widget, append `&ui=inline` (or `?ui=inline` if there is no `?` yet) while preserving all existing query parameters verbatim. Leave plain Markdown links unchanged.
  - Follow the host's theming and CSP rules (use host semantic CSS variables so both light and dark modes look sharp, keep inline height compact, and never hardcode external unallowlisted scripts).
- **Text / CLI Fallback:** When the host does not support inline HTML widgets, present a crisp, compact Markdown table with separate outbound and return date/time columns (for round-trip flights), stops with layover airports, price, and clickable `booking_url` links.
- Keep free POIs (`free_entry: true`) clearly marked as free with no booking link required.
