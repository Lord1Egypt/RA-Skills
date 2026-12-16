# Sources — what was measured, and how to add another

I tested every row below with a live request on 2026-12-14, from a Linux host over plain HTTP. Where the row says so, I tested again with a headless Chromium. Test route: JFK→LHR, one-way, economy.

Do not trust a source because it renders in a browser. Trust it because a script can read it.

## Result

| Source | Method | Result | Verdict |
| --- | --- | --- | --- |
| Google Flights | `fast-flights` 3.1.0 | parsed itineraries, prices, airline codes, stops, duration | **shipped, default** |
| Duffel | REST v2, test token | reachable, HTTP 401 without a token | **shipped, token required** |
| Travelpayouts (Aviasales) | REST v3, free token | reachable, HTTP 401 without a token, cached prices | **shipped, token required** |
| Booking.com Flights | plain HTTP | HTTP 202 challenge on the index, HTTP 403 on the results API | blocked |
| Booking.com Flights | warmed headless Chromium | `api/flights/` returns JSON, 464 offers, USD prices | **shipped** |
| Trip.com | plain HTTP | "complete the verification test" wall | blocked |
| Kayak | plain HTTP | 200 JS shell, zero prices | not parseable |
| Kayak | headless Chromium | blank page, 929 characters | blocked |
| Kayak internal `a/api` | plain HTTP | HTTP 404 | gone |
| Skyscanner | plain HTTP | 200, one line of text | not parseable |
| Skyscanner `conductor` API | plain HTTP | HTTP 403 | keyed, closed |
| Kiwi.com | plain HTTP | 200, 3 KB shell | not parseable |
| Kiwi `api.skypicker.com` | plain HTTP | HTTP 404 | retired |
| Momondo | plain HTTP | Kayak shell family | not parseable |
| Amadeus test API | plain HTTP | connection timeout, IPv4 and IPv6 | unreachable from this host |
| FlightAware | plain HTTP | 200, 268 KB schedule table | schedules only, no price |

## Corrected finding about near-term dates

An early test on a long-haul route failed three times in a row for a date six days out. A later test of the same route and date returned a normal result. A date two days out also parsed.

So the rule is not "near-term dates cannot be read". The failure is intermittent and unrelated to the date. Some responses arrive as a valid page with no readable result block.

Keep the guard anyway: retry twice, then report the date as **not retrieved**. Never report it as an empty window. One failure is not a trend, and one success does not prove the source stable.

## Adapter interface

Each source is one class in `scripts/watch.py`:

- `name` — the value accepted by `--source`.
- `needs` — prerequisites such as `env:TOKEN` or `pkg:module`.
- `scan(pair, opts)` — return a `Scan` holding `Offer` objects, or set `Scan.error`.

Add a source in four steps. Write the class. Add it to `ADAPTERS`. Add its prerequisites to this file. Test one date pair before you trust it.

An `Offer` carries `price`, `currency`, `airlines`, `stops`, `duration_min`, `legs`, and `bookable`. Set `bookable=True` only when the source returns a live offer with an expiry, as Duffel does. A scraped "from" price is not bookable.

## How the Booking adapter works

Booking serves flights from `flights.booking.com`, a separate app with its own JSON API: `https://flights.booking.com/api/flights/`.

A cold request returns HTTP 403. The same request succeeds after a browser loads `www.booking.com/flights/index.en-us.html` once. That load sets the WAF cookie, and the API then answers with structured offers.

The adapter warms one browser session per scan, then calls the API through that session. It renders no result page and parses no HTML.

Measured on 2027-03-10 for JFK→LHR one-way: the aggregation held 464 offers. The API returned 15 per response. The cheapest was USD 267.51 on Icelandair via Keflavik.

The API honours `currency`, `locale`, `sort`, `cabinClass`, `adults`, `depart`, `return`, and `type=ONEWAY|ROUNDTRIP`. It returns proto3 money as `{units, nanos}`, durations in seconds, and carriers per leg.

Booking's segment time includes layovers. The adapter reports air time from the legs, and puts the difference in the `lay` column.

Google's parser fails when `max_stops` goes into the query. It returned `IndexError: list index out of range` on all three dates of a JFK→LHR test. The adapter leaves the query unfiltered and applies every hard limit after the fetch. Keep it that way.

Booking returns its cheapest fifteen offers. A preferred airline can be missing from that short list even when it serves the route.

Treat this adapter as best-effort. It depends on a private endpoint and a bot cookie. Booking can change either without notice.

## Adding another source

## Scheduling outside the skill

The skill does one scan and exits. Schedule it yourself.

Daily at 08:00 with cron:

```
0 8 * * * $HOME/.local/share/flight-watch/.venv/bin/python \
  $HOME/pool/git/ai-thoughts/.opencode/skills/flight-fare-watch/scripts/watch.py \
  --from JFK --to LHR --start 2027-03-10 --days 3 --json >> $HOME/.local/share/flight-watch/daily.log 2>&1
```

A systemd timer is equivalent. Keep one `--data-dir` per route so the trend series stays clean.
