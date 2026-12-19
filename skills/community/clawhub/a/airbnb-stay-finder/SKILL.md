---
name: airbnb-stay-finder
description: "Search Airbnb by destination, dates, guests, and nightly price cap, distinguishing displayed multi-night totals from per-night prices and returning ranked stays as JSON."
capabilities: [read]
keywords: [airbnb, travel, stays, price-filter, nightly-rate, ranking]
platform: [android, ios]
---

# Airbnb stay finder

Search the Airbnb app by location, dates, guest count, and maximum nightly rate, then return ranked stays in structured JSON. The runner explicitly separates each card's displayed multi-night total from its per-night price because Airbnb mobile cards often show total stay pricing even when filtered by nightly cap.

## Capabilities and pause gates

- **Capabilities:** `read`
- **Pause gate:** Read-only. Never taps Reserve, starts a booking, saves to a wishlist, or messages a host unless explicitly asked.

## Inputs

| Environment variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `LUSOR_API_KEY` | Yes | | Lusor API key from the workspace sidebar |
| `LUSOR_DEVICE_ID` | No | First connected phone | Target phone id |
| `DESTINATION` | No | `Alfama, Lisbon` | Search destination |
| `NIGHTS` | No | `3` | Length of stay in nights |
| `CHECK_IN` | No | Next available weekend | Optional check-in date (`YYYY-MM-DD`) |
| `CHECK_OUT` | No | Derived from `NIGHTS` | Optional check-out date (`YYYY-MM-DD`) |
| `GUESTS` | No | `2` | Number of adult guests |
| `MAX_NIGHTLY_USD` | No | `120` | Maximum nightly rate cap in USD |
| `MAX_RESULTS` | No | `5` | Number of ranked stays to return |
| `MAX_CREDITS` | No | `300` | Credit cap passed to `lusor.agent()` |

## Run it

```bash
npm install
LUSOR_API_KEY="lusor_..." DESTINATION="Alfama, Lisbon" NIGHTS=3 GUESTS=2 MAX_NIGHTLY_USD=120 npm start
```

Typecheck the runner:

```bash
npm run typecheck
```

## Output

The runner validates and prints JSON matching [`output.schema.json`](output.schema.json). See [`sample-output.json`](sample-output.json) for a verified real-phone run in Alfama, Lisbon (5 ranked stays led by Adiça House at `$189` for 3 nights / `$62.93` per night, `4.89` rating, `378` reviews, Guest favorite).

## Do not book unless explicitly asked

- Never tap Reserve, Request to book, or any payment control unless explicitly asked.
- Never message hosts or tap the wishlist heart icon unless explicitly asked.
- Dismiss sign-in sheets and optional cookie banners so the search stays signed out and read-only.
