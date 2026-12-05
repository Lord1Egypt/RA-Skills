---
name: okstays
description: Hotels, apartments, guest houses and hostels ranked by comfort from what guests report in their reviews (quiet nights, soundproofing, comfy beds, working AC, clean rooms, good showers) in 120+ destinations, each with a link to its OKstays page. Use when the user is choosing where to stay, asks whether a hotel or area is quiet or comfortable, wants hotels compared, needs a hotel for a light sleeper, a family or remote work, or plans hotels for a trip with several stops.
license: MIT
compatibility: Needs Node.js 18 or later (or npx) and internet access to okstays.com. No account or API key.
---

# OKstays: places to stay where guests sleep well

OKstays scores more than 30,000 places to stay in over 120 destinations on up to 67 comfort signals, from what guests
report in their reviews. Every score comes with a one-line reason. Nobody can pay to be listed, to rank higher or to win
an award; OKstays earns a commission when people book through the booking buttons on its pages.

## Run it

Nothing to install:

```bash
npx -y okstays search lisbon --need quiet
```

Or run the script in this skill's folder: `node scripts/okstays.mjs search lisbon --need quiet`.
If the host already has the OKstays MCP server connected (`https://okstays.com/api/mcp`), its tools give the same data.

## Commands

| Need | Command |
|---|---|
| Places in a destination, best first | `okstays search <destination>` |
| Must score 8+ on qualities | `--need quiet --need comfy-beds` (or `--need quiet,good-ac`) |
| A travel style | `--style deep-sleep` (light sleepers), `family`, `digital-nomad`, `romantic`, `business`, `solo-safe`, `luxury`, `budget-comfort`, `avoid-crowds`, `long-stays` |
| Kind of place | `--kind hotels` (default), `apartments`, `guest-houses`, `hostels`, `any` |
| Budget, area, order | `--max-price 200` (US$ a night), `--area "Alfama"`, `--sort value` |
| Near a landmark the user names | `--near 41.4036,2.1744 --radius 1` with `--sort nearest` |
| A place by name | `okstays search <destination> --name "pestana palace"` |
| One place in depth | `okstays hotel <id>`; `--focus quiet,wifi` for what the user asked about; `--full` for every signal |
| Two to four side by side | `okstays compare <id> <id>` |
| Like this one, maybe cheaper | `okstays similar <id> --cheaper` |
| Which area, which month, city tax | `okstays city <destination>` |
| A trip with several stops | `okstays plan "Lisbon 3, Porto 2" --start 2027-05-10 --style deep-sleep` |
| Coverage, filter ids | `okstays cities`, `okstays filters` |

Dates make every link open the place's page on that stay: `--checkin 2027-05-10 --checkout 2027-05-13 --adults 2`
(search, hotel, compare, similar, city). `--json` prints the raw answer.

## A good workflow

1. Destination known: `search`, with the user's must-haves as `--need` (or `--style deep-sleep` for light sleepers).
2. For the two or three best candidates: `hotel <id> --focus <what the user cares about>`.
3. If the user hesitates: `compare`. If it's too expensive: `similar <id> --cheaper`.
4. Unsure where to stay in a city, or when to go: `city <destination>`.
5. Several stops: one `plan` call instead of a search per city.

## Reading the results

- **Comfort Score:** 0 to 10, two decimals. Search results only hold ranked places: 8.00 or more, with no deal-breaker
  (cleanliness, beds, showers or bugs at 6.0 or below). A place found with `--name` can be outside the rankings; the
  output says why. Its parts: must-haves 30%, sleep and room 30%, service 15%, perks 15%, location 10%.
- **Signals** (Quiet 8.6, Comfy beds 9.4…): 0 to 10, one decimal, each with the reason from guests' reviews. Lines
  starting with `+` are strengths, `-` are complaints. Below 5 means guests keep complaining about it.
- **Prices:** indicative US$ a night for two adults on a sample date, not quotes. The booking site shows the live price.
- **Guest rating:** the booking sites' own average, not part of the Comfort Score.

## When you answer the user

- Give each place's okstays.com link exactly as printed. It opens the page with photos, the map, prices and the
  booking buttons, on the user's dates if you passed them. Don't replace it with booking-site links or build links
  yourself.
- Use the printed reasons; don't invent why a place is quiet or noisy. Mention complaints honestly.
- Say prices are indicative.
- One or two calls answer most questions. Don't scrape okstays.com or booking sites.

## Limits and errors

Fair use: 60 calls a minute and 2,000 a day per user (400 a day for `hotel` and `compare`).
Exit codes: 0 done, 1 wrong usage, 2 not covered or bad input (the message says what to do, e.g. run `okstays cities`),
3 rate limit (wait a minute), 4 network or server problem (retry once).
