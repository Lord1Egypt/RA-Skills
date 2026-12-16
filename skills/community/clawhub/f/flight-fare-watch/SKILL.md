---
name: flight-fare-watch
description: "Watch flight fares for one route across a date window and report the cheapest fare a person can buy, with price history, airline preference and stop limits. Use when the user asks to track flight prices, find the cheapest airfare between two cities, monitor fares over several days, compare airlines on a route, or record fare trends. Runs on Google Flights with no account. Booking, Duffel and Travelpayouts are optional."
---

# flight-fare-watch

One command runs one scan. The scan reads one route across a departure window and reports the cheapest fares. It appends each observation to a history file. It buys no ticket and schedules no run.

## When to use

- The user names two airports or cities and asks for the cheapest fare.
- The user gives a travel period and wants to compare departure dates.
- The user names an airline and asks what it costs against the cheapest option.
- The user wants to watch a fare over days, or keep a record to decide when to buy.

## Defaults

Single trip, one stop, 24 hours, economy, one adult, USD. A route and a start date are enough. The report repeats these defaults on its first line.

Ask only when the answer changes the result. Ask for round-trip when the user mentions a return. Ask for an airline when the user names one. Ask for another limit when the user states one.

Do not interview the user for flags. Run the defaults, then offer the flags that narrow the result.

## Install

Run these commands once:

```sh
VENV=~/.local/share/flight-watch/.venv
python3 -m venv "$VENV"
"$VENV/bin/pip" install -r scripts/requirements.txt
```

Add the optional Booking.com support when you need it:

```sh
"$VENV/bin/pip" install -r scripts/requirements-booking.txt
"$VENV/bin/playwright" install chromium
```

## Run one scan

```sh
~/.local/share/flight-watch/.venv/bin/python scripts/watch.py \
  --from JFK --to LHR --start 2027-03-10 --days 3
```

The last line gives the offer count, the query count, and the history path.

## Flags

| Flag | Meaning | Default |
| --- | --- | --- |
| `--from`, `--to` | IATA airport or city code | required |
| `--start` | First allowed departure date, `YYYY-MM-DD` | required |
| `--days` | Departure window width | `3` |
| `--trip` | `one-way` or `round-trip` | `one-way` |
| `--return-days` | Return window width | equal to `--days` |
| `--min-return-days` | Earliest gap before the return leg | `1` |
| `--airlines` | Preferred airlines by code or name, comma separated | none |
| `--only-airlines` | Make `--airlines` a hard filter | off |
| `--max-stops` | Hard limit, `0` means nonstop only, `-1` means any | `1` |
| `--max-duration` | Hard limit on total hours, `-1` means any | `24` |
| `--cabin` | `economy`, `premium-economy`, `business`, `first` | `economy` |
| `--pax` | Adult passengers | `1` |
| `--currency` | ISO currency code | `USD` |
| `--source` | `google`, `booking`, `duffel`, `travelpayouts`, or `auto` | `google` |
| `--data-dir` | History location | `~/.local/share/flight-watch` |
| `--from-city`, `--to-city` | Display labels for the two cities | taken from the source |
| `--target` | Flag fares at or below this price | none |
| `--json` | Machine-readable output | off |
| `--spacing` | Seconds between queries | `3` |
| `--retries` | Retries per failed date | `2` |
| `--proxy` | Proxy URL for the Google adapter | none |
| `--browser-path` | Chromium binary for the Booking adapter | auto-detect |
| `--booking-warm` | Milliseconds to warm the Booking session | `4000` |

## Read the output

The first line gives the route by code, with the city names when a source supplies them.

The table gives one row per departure date: price, airlines, stops, air time, layover, and the change against the median.

- `stops` gives the count and the connection airports, for example `1 ICN`. A round-trip counts one stop per direction and never counts the turnaround.
- `dur` is air time. `lay` is the total layover. A cheap fare with a long layover is not a cheap trip.
- `NOT RETRIEVED` is a failed read. It is not an empty window. Retry it later.
- `FILTERED` means the source answered and a limit dropped every offer. Say which limit, then offer to raise it.

Under the table, `airlines` expands each code. `preferred airlines` gives the cheapest fare per named airline and its premium. `at or below target` lists the offers under `--target`. `book:` gives one link per date pair from a source that returns a bookable fare.

Add this sentence when you report a fare: the price is indicative until checkout. The seller adds bags, seats and card fees.

## Sources

| `--source` | Needs | Returns | Verified here |
| --- | --- | --- | --- |
| `google` | nothing | indicative fares, airline codes, stops, times | yes |
| `booking` | `playwright` and Chromium | bookable fares, legs, carriers, a search link | yes |
| `duffel` | `DUFFEL_TOKEN` | live bookable offers with an expiry | no, token required |
| `travelpayouts` | `TRAVELPAYOUTS_TOKEN` | cached fares per date | no, token required |

Google needs no account and no browser. Start there.

Booking returns a bookable fare and a link. Use it when the user already books there.

Duffel is the only source with an offer expiry. Use it to confirm a fare before the user pays.

Travelpayouts serves cached prices. Use it to widen the window, never to confirm a fare.

Name two sources to compare them: `--source google,booking`. The report adds a `by source` block.

## History and trend

Each scan appends to `<data-dir>/runs.jsonl`. A failed date writes a record too, so gaps stay visible.

The median needs three earlier runs with the same query and the same limits. Before that the column reads `no baseline`.

Keep one data directory per route. A shared directory mixes series.

## Exit codes

| Code | Meaning | Action |
| --- | --- | --- |
| `0` | Every date retrieved | report the result |
| `2` | Some dates failed | report the result, list the failed dates |
| `3` | No date retrieved | report the failure, change nothing |
| `4` | Bad input or no usable source | fix the command line |

## Limits

I measured these facts. See `reference/sources.md` for the test record.

- The price is a fare, not a total. Bags, seats and card fees arrive at checkout.
- A read can fail intermittently. A retry after a few minutes often succeeds.
- One stop and 24 hours are defaults, not facts. Set `-1` to lift either.
- Booking returns its cheapest fifteen offers and can break without notice.
- Travelpayouts serves cached prices. They can lag the live fare.
- The skill does not convert currency. One scan uses one currency.

## Boundaries

- Do not book a ticket from this skill.
- Do not report a failed read as a cheap day.
- Do not compare prices across different currencies, cabins, or bag assumptions.
- Do not schedule a run inside the skill. Use cron or a systemd timer outside it.

## Reference

- `reference/sources.md` — measured source survey, the adapter interface, and cron examples.
- `scripts/watch.py` — the scanner.
- `scripts/requirements.txt` — the core packages.
- `scripts/requirements-booking.txt` — the optional Booking.com package.
