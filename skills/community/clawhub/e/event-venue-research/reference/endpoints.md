# event-venue-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Only the endpoints used by this workflow. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**19 endpoints across 3 platform group(s).**

## Ticketmaster (11)

### `ticketmaster_attraction`

- **HTTP:** `GET /ticketmaster/attraction`
- **What:** Get a Ticketmaster attraction. Returns one Ticketmaster attraction (artist, team or other event entity) by numeric `id`: name, synopsis, image, URL, classification (segment, genre, sub-genre) and `has_artist_video`. Past performance `setlists` and `setlist_source_url` appear only when available. An unknown attraction returns 404.
- **Params:** `id` (string, **required**) — Numeric Ticketmaster attraction id

### `ticketmaster_attraction_events`

- **HTTP:** `GET /ticketmaster/attraction-events`
- **What:** List an attraction's Ticketmaster events. Lists upcoming Ticketmaster events for the attraction with numeric `id`. `page` is zero-based, 0 to 49, default 0; `sort` is `relevance` or `date` (default). Each event has title, start time, time zone, venue, attractions, presales, seat map and status flags such as `sold_out` and `cancelled`. The response gives `total`.
- **Params:** `id` (string, **required**) — Numeric Ticketmaster attraction id; `page` (integer, optional) — Zero-based page (0-49); `sort` (string, optional) — Result order

### `ticketmaster_discover_categories`

- **HTTP:** `GET /ticketmaster/discover-categories`
- **What:** List Ticketmaster discover categories. Lists every current Concerts, Sports, Arts & Theater, and Family category with pagination. Section accepts `all`, `concerts`, `sports`, `arts-theater`, and `family`.
- **Params:** `page` (integer, optional) — One-based page; `per_page` (integer, optional) — Categories per page; `section` (string, optional) — Discover section

### `ticketmaster_discover_category_events`

- **HTTP:** `GET /ticketmaster/discover-category-events`
- **What:** List events in a Ticketmaster discover category. Lists events in a Ticketmaster discover category, identified by `category_id` from `ticketmaster-discover-categories`. `page` is zero-based, 0 to 49. Each event has title, start time, time zone, venue, attractions, presales, seat map and status flags such as `sold_out` and `cancelled`. The response gives `total` and `count`.
- **Params:** `category_id` (string, **required**) — Ticketmaster discover category id; `page` (integer, optional) — Zero-based page

### `ticketmaster_discover_cities`

- **HTTP:** `GET /ticketmaster/discover-cities`
- **What:** List Ticketmaster discover cities. Lists Ticketmaster's discover city destinations for a `country` (two-letter code, default `US`). Each city has a `slug`, name, canonical URL, locale and image. `page` starts at 1 and `per_page` runs 1 to 100. The response gives `total`. Pass a city `slug` to `ticketmaster-discover-city-events`.
- **Params:** `country` (string, optional) — Two-letter country code; `page` (integer, optional) — One-based page; `per_page` (integer, optional) — Cities per page

### `ticketmaster_discover_city_events`

- **HTTP:** `GET /ticketmaster/discover-city-events`
- **What:** List events in a Ticketmaster discover city. Lists events for a Ticketmaster discover city, identified by `city` (a slug from `ticketmaster-discover-cities`) and `country` (two-letter code matching the city, default `US`). It covers all municipalities grouped under that destination. `page` is zero-based, 0 to 49. Each event has title, start time, venue, attractions and status flags.
- **Params:** `city` (string, **required**) — Ticketmaster discover city slug; `country` (string, optional) — Two-letter country code matching the selected city; `page` (integer, optional) — Zero-based page

### `ticketmaster_event`

- **HTTP:** `GET /ticketmaster/event`
- **What:** Get a Ticketmaster event. Returns one Ticketmaster event by `id`: title, description, start time, time zone, currency, venue, attractions, classification, presales, on-sale time, seat map URL, and flags for sold out, cancelled, postponed, rescheduled and virtual. An unknown event returns 404; a concluded or removed event returns 410.
- **Params:** `id` (string, **required**) — Ticketmaster event id

### `ticketmaster_search_events`

- **HTTP:** `GET /ticketmaster/search-events`
- **What:** Search Ticketmaster events. Searches Ticketmaster events by artist, event, team, or venue. A zero total with an empty events list is a valid no-results response. The sort enum accepts `relevance` and `date`.
- **Params:** `page` (integer, optional) — Zero-based page (0-49); `q` (string, **required**) — Artist, event, team, or venue query; `sort` (string, optional) — Result order

### `ticketmaster_suggest`

- **HTTP:** `GET /ticketmaster/suggest`
- **What:** Suggest Ticketmaster artists, events, and venues. Returns autocomplete suggestions for a partial artist, event, team or venue name in `q`. Each suggestion has a title, `type`, category, URL, image and, when available, an `event_count`. The response also gives the echoed `query` and the `count` of suggestions.
- **Params:** `q` (string, **required**) — Partial artist, event, team, or venue query

### `ticketmaster_venue`

- **HTTP:** `GET /ticketmaster/venue`
- **What:** Get a Ticketmaster venue. Returns one Ticketmaster venue by numeric `id`: name, address, city, state, country, postal code, coordinates, time zone, image, URL and visitor information as name and text entries. `seat_maps` and `city_categories` are omitted when none exist. An unknown venue returns 404.
- **Params:** `id` (string, **required**) — Numeric Ticketmaster venue id

### `ticketmaster_venue_events`

- **HTTP:** `GET /ticketmaster/venue-events`
- **What:** List a venue's Ticketmaster events. Lists upcoming Ticketmaster events at the venue with numeric `id`. `page` is zero-based, 0 to 49, default 0; `sort` is `relevance` or `date` (default). Each event has title, start time, time zone, attractions, presales, seat map and status flags such as `sold_out` and `cancelled`. The response gives `total`.
- **Params:** `id` (string, **required**) — Numeric Ticketmaster venue id; `page` (integer, optional) — Zero-based page (0-49); `sort` (string, optional) — Result order

## TicketWeb (3)

### `ticketweb_event`

- **HTTP:** `GET /ticketweb/event`
- **What:** Get a TicketWeb event. Returns details for one TicketWeb event: venue, dates, age restriction, delivery methods, and per-tier ticket pricing (base price, fee breakdown, and total) when tickets are on sale. `has_tickets` is false and `sections` is empty for a free/RSVP event with no paid tickets, a sold-out event, or an access-code-gated event -- TicketWeb's own data does not reliably distinguish these three cases at this level, so the response reports the shared observable state (no purchasable sections) rather than guessing which applies.
- **Params:** `id` (string, **required**) — Numeric TicketWeb event id

### `ticketweb_search`

- **HTTP:** `GET /ticketweb/search`
- **What:** Search TicketWeb events. Searches TicketWeb events by artist, event, or venue. A zero count with an empty events list is a valid no-results response. availability is one of `in_stock`, `sold_out`, `unknown` per event.
- **Params:** `page` (integer, optional) — One-based result page, 1-50; `q` (string, **required**) — Artist, event, or venue query

### `ticketweb_venue`

- **HTTP:** `GET /ticketweb/venue`
- **What:** Get a TicketWeb venue. Returns one TicketWeb venue's detail (name, address) plus one page of its upcoming events. A zero count with an empty events list on page 1 is a valid "no upcoming events" response.
- **Params:** `id` (string, **required**) — Numeric TicketWeb venue id; `page` (integer, optional) — One-based page of upcoming events, 1-50

## Songkick (5)

### `songkick_artist_calendar`

- **HTTP:** `GET /songkick/artists/calendar`
- **What:** Get a Songkick artist’s upcoming shows. List upcoming concerts from the artist’s tour calendar. Follow next_page to continue. Events retain published locations, times, and ticket links.
- **Params:** `artist` (string, **required**) — Numeric artist ID or canonical slug from the Songkick artist URL; `page` (integer, optional) — Page number from the artist calendar

### `songkick_event`

- **HTTP:** `GET /songkick/events/lookup`
- **What:** Get a Songkick event. Get the native event record for a concert, festival occurrence or livestream, plus a page object with the event page's timeline, line-up, venue block, additional details, related events, live reviews and media previews when the page shows them. Provide the event slug and kind. Festival occurrences also require the parent series slug.
- **Params:** `event` (string, **required**) — Numeric event ID or canonical slug; `festival` (string, optional) — Parent festival series ID or canonical slug required for a festival occurrence; `kind` (string, **required**) — Type of event URL

### `songkick_metro_calendar`

- **HTTP:** `GET /songkick/metros/calendar`
- **What:** Get a Songkick metro calendar. List public events for a metro area by date range, genre, or a published period. Combine genre and period when that calendar advertises the genre. Without a genre or period filter, the response includes advertised filter values when present.
- **Params:** `genre` (string, optional) — Genre selector; `max_date` (string, optional) — Inclusive last date in YYYY-MM-DD form; `metro` (string, **required**) — Numeric metro ID or canonical slug from the metro index; `min_date` (string, optional) — Inclusive first date in YYYY-MM-DD form; `page` (integer, optional) — Results page beginning at one; `period` (string, optional) — One of the currently published periods for this metro

### `songkick_search`

- **HTTP:** `GET /songkick/search`
- **What:** Search Songkick events and directories. Search upcoming or past concerts and festival occurrences, artists, venues, and cities. Leave type empty for mixed results. A festival result includes the occurrence ID and a full URL with its series and occurrence slugs. Returns the next page when the source publishes one.
- **Params:** `page` (integer, optional) — Results page beginning at one; `q` (string, **required**) — Search text; `type` (string, optional) — Result type. Omission or an empty value selects all results

### `songkick_venue_calendar`

- **HTTP:** `GET /songkick/venues/calendar`
- **What:** List upcoming concerts at a Songkick venue. Get the venue’s upcoming concert calendar. Use the canonical venue slug and follow the source’s next page when present. The response preserves the original MusicEvent fields, including ticket offers when published.
- **Params:** `page` (integer, optional) — Results page beginning at one; `venue` (string, **required**) — Numeric venue ID or canonical slug from the Songkick venue URL
