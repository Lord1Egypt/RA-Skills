---
name: broadcast-coverage-comparison
description: Compare indexed television news coverage across stations with Crawlora GDELT TV search, station counts, daily timelines, and station discovery. Use for a bounded broadcast topic brief with speech and on-screen text, station windows, processing lag, and capped counts kept distinct.
---

# Broadcast coverage comparison

## Access and scope

Set `CRAWLORA_API_KEY` to your Crawlora key. Prefer the listed Crawlora MCP tools
when connected; otherwise use the bundled `scripts/crawlora.sh`, which sends
`x-api-key` to `https://api.crawlora.net/api/v1`. Read
[reference/endpoints.md](reference/endpoints.md) for exact methods and parameters.
Check application `code` as well as HTTP status; payloads are inside `data`.
Stop on authentication errors, back off on `429`, and retry a transient upstream
failure once. Bound calls/pages by the requested scope and credit budget. Retain
source IDs, URLs, source dates, and observation/crawl times separately.

Compare how a topic is represented in GDELT's indexed television material.
Establish stations, topic terms, match channel, date window, and comparison
metric before querying. This describes indexed coverage, not public opinion or
verified audience exposure.

## Discover coverage and define equivalent queries

- Use station details to discover allowed station codes, countries, and their
  available windows; `match_channel=onscreen_text` lists the smaller set of
  stations with searchable on-screen text. Confirm actual channel/time coverage rather than assuming every
  declared station has the same archive or processing freshness. Public TV index
  results can lag broadcasts; recent absence may be processing delay.
- Keep speech and on-screen text separate. `caption` and `transcript` search the
  same spoken text, so do not report them as two sources. `onscreen_text` is a
  different index and cannot be combined with them; run it as its own query.
  Spoken text comes from broadcaster captions or speech-to-text and on-screen
  text from OCR, so neither is verified wording.
- Build matching query ledgers for compared stations. Repeated positive terms
  within one channel are OR'd; exclusions require absence. A station/exclusion-
  only query is invalid: supply a positive content field. Each phrase has the
  documented five-word cap, and all terms together have 100 characters. There are no show, weekday, topic-entity, or
  image-label filters. Do not add a hypothetical free-text query field.
- Use either relative `timespan` or an absolute `from`/`to` window, not both.
  Station chart accepts one to six stations as repeated `station` parameters;
  timelines take one station per call. Store exact query, raw timestamps, source URL, and cutoff.

```sh
scripts/crawlora.sh /gdelt/tv-stationdetails
scripts/crawlora.sh /gdelt/tv-stationchart station=CNN station=MSNBC caption="climate change" timespan=7d
scripts/crawlora.sh /gdelt/tv-timeline station=CNN caption="climate change" timespan=7d
```

## Compare metrics and inspect supporting material

Station-chart `count` is a station's number of matches in the window. Timeline
values are matches per day. Neither is airtime, and neither is a share of
everything a station broadcast. When `capped` is true, only the newest matches
were counted, days before `cutoff_day` are missing, and that day may be partial:
report the count as a minimum, and shorten the window before ranking stations. Timelines are always
daily; there is no TV `smooth` parameter. Label unavailable periods instead of
filling them with zero.

Inspect a bounded clip/search sample with timestamps and source links to qualify
framing, false matches, or repeated segments. Search returns the newest matches
first, at most 1,000, so a sample from a busy topic covers only recent days. Several matches within a broadcast
are not unique viewers, distinct stories, or independent reporting. Quote briefly
and attribute captured speech/text; OCR/ASR output is not a verified transcript.
Do not compute total-airtime shares or cross-station audience shares without
compatible denominators supplied by an independent source.

Return a query/coverage ledger, metric-specific comparison tables/timelines,
sampled material, processing and coverage gaps, and supported framing observations.
More indexed coverage does not establish belief, endorsement, bias, popularity,
or a causal effect on an audience. Do not schedule tracking or contact stations
from a one-off comparison request.
