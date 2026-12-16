# Hunt fields: exact rules

The hunt brief is validated server-side by Fless before a hunt is created or
a link is built. This is the exact contract (source:
`https://fless.io/hunt-how-to.md` + `HuntCreate` schema at
`https://fless.io/api/v1/openapi.json`).

## Required for a complete brief

| Field | Type | Rules |
|---|---|---|
| `city_id` | integer | Must be a LIVE city. Live cities: `search_cities` or `GET https://fless.io/api/v1/cities/listing` (coming-soon cities are waitlist-only -> error COMING_SOON_CITY). |
| `min_price` | number | Monthly USD, >= 0 |
| `max_price` | number | Monthly USD, must be > min_price (else PRICE_RANGE_INVALID) |
| `bedrooms` | string | One of: `"0"` (Studio), `"1"`, `"2"`, `"3"`, `"4"`, `"4+"` (4-or-more), `"studio"`. Matching is set-intersection with building options; Studio = 0. |
| `move_in_date` | string | `YYYY-MM-DD`, strictly in the future (else INVALID_MOVE_IN_DATE_PAST) |
| `proximity_criteria` | array | 1+ POIs the hunt centers on: `{name, address?, latitude, longitude, category?, max_distance}`; `max_distance` in miles, 0.1 to 10, default 0.2. Find POIs with the public `search_places` tool / `GET https://fless.io/api/v1/agent/places?city=...` and pass the chosen place's latitude/longitude. |

## Optional fields

| Field | Notes |
|---|---|
| `name` | Optional; omit it and Fless derives the title: `2 bed near {first POI}` when bedrooms are set, `Hunt near {first POI}` when not, `Hunt in {City}` when no POI resolves. Custom names are kept verbatim. |
| `amenities` | SHAPE DIFFERS BY SURFACE: `create_hunt` (MCP/REST) takes an ARRAY of amenity names; `build_hunt_link` takes a dict `{amenity_name: true}`. Canonical keys below; unknown keys are auto-normalized when a synonym matches (e.g. `"gym"` -> `"Fitness Center"`), flagged in `issues` |
| `additional_questions` | Free-text questions answered per building (3 free per hunt); the right place for pet-breed, parking-cost, income-limit/Section 8 questions. Array of strings. |
| `tour_preference` | Subset of: `"Guided"`, `"Self-guided"`, `"Virtual"` |
| `calendar_availability_mode` | `"all_must_be_free"` or `"any_can_be_free"`: how the renter's calendar gates the tour times buildings are offered. Consumer tools only. |
| `policies` | Dict; rarely needed, prefer `additional_questions` |

## Canonical amenity keys (57)

Use these exact keys (substring matching applies, e.g. "Pool" matches
"Swimming Pool", but "Gym" does NOT match "Fitness Center"):

24/7 Security, Air Conditioning, Balcony/Patio, BBQ/Picnic Area, Bike Repair
Station, Bike Storage, Billiards Table, Business Center, Car Wash Bay,
Ceiling Fans, Clubhouse/Community Room, Coffee Bar, Community WiFi, Concierge,
Controlled Access Entry, Co-Working Spaces, Doorman, Dry Cleaning Service,
Elevator, EV Charging Stations, Fiber Optic Internet, Fire Pit, Fitness
Center, Game Room, Guest Parking, Guest Suites, Hardwood Floors, In-unit
Fireplace, Intercom System, Keyless Entry, Laundry (In-Unit), Laundry
(On-Site), On-Site Management, On-Site Maintenance, Outdoor Kitchen, Outdoor
Lounge, Package Lockers, Package Receiving, Parking Garage, Parking (Outdoor),
Pet-Friendly Policies, Pet Park, Pet Spa, Playground, Resident Lounge,
Rooftop Deck, Sauna, Security Cameras, Shuttle Service, Smart Home Features,
Storage Unit, Swimming Pool, Theater Room, Utilities Included, Walk-In
Closets, Window Coverings, Yoga Studio

Common safe synonyms that auto-normalize: gym -> Fitness Center, pool ->
Swimming Pool, dog park -> Pet Park, in-unit laundry -> Laundry (In-Unit).

## Binary restrictions: ask before creating the hunt

Some criteria disqualify buildings outright. If any apply, make them part of
the brief (in `amenities`/`additional_questions`):

- **Age-qualified housing (55+/62+)**: excludes under-threshold residents.
  Ask: "Will every household member be 55+?" If no, add a question ruling out
  age-qualified communities; if yes and desired, say so explicitly.
- **Pets**: dogs/cats are commonly rejected or restricted by breed/weight
  (service animals exempt). Ask for animal type, breed, weight.
- **Smoking**: many buildings are entirely smoke-free.
- **Income limits**: some buildings are income-restricted (e.g. 80% AMI,
  Section 8). Surface as a question if budget is near the limit for the area.

The matched list returned by `create_hunt` / `get_hunt_matches` carries each
building's `screening_policies` so you can verify these against reality
before approving outreach (references/API.md).

## Credit pricing (state factually when asked)

New users get a 15 day free trial (unlimited hunts, no credit card). After
the trial: 30 credits included, hunts cost 5.

After your trial, per-item costs:

- First hunt free; signup grants 25 credits + 5/month; a hunt costs 5 credits.
- 5 building outreach contacts per hunt free (email or website contact form), extras 1 credit.
- Optional upgrades at creation: advanced matching (3), premium matching (5).
- Credits: $20/200, $40/450, $80/950, purchased via `create_credit_invoice`
  (BitCart checkout the renter completes in their browser) or the web app.

## Error codes

`CITY_NOT_FOUND`, `COMING_SOON_CITY`, `INVALID_MOVE_IN_DATE_PAST`,
`PRICE_RANGE_INVALID`, `INVALID_REQUEST` (bad enum/format; message names the
field), `MISSING_FIELDS`, `RATE_LIMITED` (honor Retry-After),
`LINK_EXPIRED` (rebuild the link), plus the account/hunt codes `UNAUTHORIZED`,
`ACCOUNT_EXISTS`, `CODE_EXPIRED`, `INVALID_CODE`, `FORBIDDEN`,
`INSUFFICIENT_CREDITS`, `INVALID_STATE`, `ALREADY_IN_HUNT`,
`AMBIGUOUS_MATCH`, `NOT_FOUND`. Recovery per code: references/ERRORS.md.
