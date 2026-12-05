---
name: spothero-parking-research
description: Compare public SpotHero airport, event, and nearby parking listings for a requested local time window. Use for rate and facility research, not reservations or availability guarantees.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# SpotHero parking research

Use the bundled helper for this skill's documented routes. Set
`CRAWLORA_API_KEY` in the environment; never put a key in a command argument or
URL. Read [reference/endpoints.md](reference/endpoints.md) for exact parameters.

## Data flow and location privacy

Before calling the API, tell the user that their requested destination or
coordinates, vehicle size, and local parking window are sent to Crawlora's API
and used to retrieve public SpotHero listings. These inputs are shared with
Crawlora and SpotHero and can reveal a location or travel plan. Make requests
only for the user's explicit parking query; do not submit a third party's
precise location or private schedule without authorization.

## Search the same parking window

1. Confirm the airport or venue, local drop-off/arrival and pick-up/departure
   times, and whether the vehicle is oversized. Do not guess a time zone. SpotHero
   rates depend on the requested window and vehicle size.
2. For an airport, resolve the IATA code with `/spothero/airports` when needed,
   then use `/spothero/airport-search` with the local `starts` and `ends` times.
3. For an event, search `/spothero/events/search` by the team, performer, or
   venue. If the query has no match and the user supplied coordinates, use
   `/spothero/events/nearby`. Resolve a selected event with
   `/spothero/events/{id}/details`; use its `parking_window` and destination
   coordinates with `/spothero/transient-search`.
4. For another location, use `/spothero/transient-search` with user-provided or
   otherwise verified coordinates and the requested local time window. Request
   only a small first page, then use the returned `@next` cursor with every
   other search parameter unchanged if the user needs more options.
5. Open `/spothero/facilities/{id}/details` for selected facility policies and
   `/spothero/facilities/{id}/reviews` only when the user asks for review
   evidence. Review pages contain ten entries; keep a small sample bounded.

## Compare and report

- Compare options for the same time window and vehicle size. Preserve currency,
  displayed total and fee fields, availability, distance or walking estimate,
  shuttle/valet details, amenities, and relevant facility restrictions.
- Treat prices and availability as a listing snapshot. An available result is
  not a held spot, reservation, or guarantee that the same rate will remain at
  checkout. Link to the source listing for current terms.
- An empty event search means no results for that query, not that an event is
  sold out or that nearby parking does not exist. Try a different event name or
  the nearby-events route when location data is available.
- This skill does not reserve, pay for, extend, or change parking. Do not ask
  for license plate or payment details.

```sh
scripts/crawlora.sh /spothero/airports
scripts/crawlora.sh /spothero/airport-search iata=JFK starts="2026-12-02T10:00:00" ends="2026-12-03T18:00:00" page_size=5
scripts/crawlora.sh /spothero/events/search query="<team_or_venue>" limit=5
scripts/crawlora.sh /spothero/events/nearby lat="<latitude>" lon="<longitude>" limit=10
scripts/crawlora.sh /spothero/transient-search lat="<latitude>" lon="<longitude>" starts="<local_start>" ends="<local_end>" page_size=5
```
