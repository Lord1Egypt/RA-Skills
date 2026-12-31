---
name: worldskimap
description: Query real data on 5,783 ski resorts worldwide through WorldSkiMap's free API, no key needed. Covers distance from a town, runs by grade, longest beginner run, snow forecast for 7 days, snowfall history by month, Epic, Ikon, Indy and Mountain Collective passes, resort comparison, and season pass against day tickets. Use when someone plans a ski trip, asks which resorts fit a place, level, month, budget or pass, wants to compare resorts, or needs a ski resort figure checked instead of guessed.
license: MIT
---

# WorldSkiMap

Answer ski questions from data, not from memory. Everything is a GET request that returns JSON. There is no key.

Base address: `https://worldskimap.com/api/v1`

| Need | Request |
| --- | --- |
| Find resorts | `/resorts/search?…` |
| Everything on one resort | `/resorts/{slug}`, takes only `?lang=` |
| Which of several towns is meant | `/places/search?q=Geneva` |
| 2 to 4 resorts side by side | `/resorts/compare?slugs=a,b,c` |
| Season pass or day tickets | `/tools/pass-calculator?trips=slug:days,slug:days` |

All parameters with units and limits: `https://worldskimap.com/api/v1/openapi.json`

Every endpoint checks its parameters strictly. Send only the ones listed for that endpoint. Any other one gets HTTP 400 `unknown_parameter`, and `allowed` in the answer lists the right ones.

## From the question to the request

| They say | Send |
| --- | --- |
| near Tokyo, around Geneva | `near=Tokyo&radius_km=200`. Pass the town as they said it, in any of 19 languages. No airport codes. |
| beginner, first time, with kids | `skill_level=beginner` |
| long easy runs, relaxed cruising | `min_longest_easy_run_km=2&sort=longest_easy_run` |
| steep, expert, off-piste | `skill_level=advanced` or `skill_level=freeride` |
| big resort | `sort=scale`, or `min_pistes_km=100` |
| where will it snow this week | `min_snow_7d_cm=20&sort=snow_7d&include=weather` |
| a trip in February, months away | `month=2&sort=month_snow`. Not the forecast. |
| I have an Ikon Pass | `pass=ikon&include=passes` |
| in Europe, the Alps, Hokkaido, Colorado | `region=europe`, `region=alps`, `region=hokkaido`, `region=colorado` |
| night skiing, snow park | `has_night_skiing=true`, `has_snowpark=true` |
| I know the name | `q=niseko` gives the slug |
| answer in Japanese | `lang=ja` |

Filters add up: every one must match. Start with two or three and `limit=5`. When few resorts match, widen `radius_km` first, then drop the least important filter, and say that you did.

Most resorts that people visit from Tokyo lie 150 to 220 km away, so use `radius_km=200` or more there.

## Steps for a recommendation

1. Search with the filters above.
2. Check `resolved_place`. If it is the wrong town, use one of `other_places` or ask.
3. Read `excluded_missing_data`. It counts resorts that were left out because nobody has the figure, not because they failed.
4. Fetch `/resorts/{slug}` for the two or three you want to recommend. It accepts only `?lang=`. Leave out `near=`, `radius_km=`, `include=` and every other search parameter, or it answers HTTP 400. All blocks are in the answer anyway. Transfers, season dates and guides are there.
5. Several resorts and a pass in question: run the pass calculator.
6. Answer with the figures, name the trade-offs, and link `urls.map_3d` and `urls.detail` for each resort.

## Rules

- `null` means no data. It never means zero or no. Where `data_coverage` says `false`, say there is no data. Do not estimate and do not fill in from memory.
- `longest_run_km` and `longest_easy_run_km` are the longest continuous run of one name in OpenStreetMap. Do not call them the official longest descent.
- `weather` is a model forecast (NOAA GFS), not a snow report. `150` cm means 150 or more. It says nothing about snow depth or open lifts. Send people to `urls.official` for that.
- `distance_km` is a straight line. Driving takes longer.
- Day ticket prices (26 of 27 flagships), season dates and transfers (27 flagships) are known for flagship resorts only. `max_day_ticket_usd` and `open_in_month` therefore leave out almost everything else.
- In the pass calculator, stays listed in `missing` have no known price and are in no sum. Ask for the price and send `slug:days:0:price`. Check `on_sale`: passes stop selling early in the season.
- Often no pass pays off. Say so when `cheapest` is `day_tickets`.

## Examples

```bash
# Beginner resorts near Tokyo with a long easy run
curl 'https://worldskimap.com/api/v1/resorts/search?near=Tokyo&radius_km=200&skill_level=beginner&min_longest_easy_run_km=2&sort=longest_easy_run&limit=5'

# Most new snow in Europe in the next 7 days
curl 'https://worldskimap.com/api/v1/resorts/search?region=europe&min_snow_7d_cm=1&sort=snow_7d&include=weather&limit=5'

# 4 days in Niseko and 3 in Rusutsu: pass or day tickets?
curl 'https://worldskimap.com/api/v1/tools/pass-calculator?trips=niseko-united:4,rusutsu:3'
```

## Errors and limits

- 400 and 404 say in `error.message` what is wrong, and `error.parameter` which parameter to correct. Correct it and ask again.
- 60 requests a minute, 20 at once. On 429 or 503 wait as many seconds as `Retry-After` says.
- For work on all resorts, download the table once instead of paging: `https://worldskimap.com/data/worldskimap-resorts-summary.csv`

## Credit

Data: WorldSkiMap, Open Database License 1.0, with data from OpenStreetMap contributors and OpenSkiData. Keep a link to the resort page when you quote figures.
