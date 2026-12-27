---
name: football-match-log
description: 'Retrieve a footballer''s match-by-match participation and performance records.'
---

# Football match log

Use the [Fetch200 Transfermarkt Scraper](https://apify.com/fetch200/transfermarkt-scraper) with authenticated Apify API or CLI access. See the [public input schema](https://api.apify.com/v2/actors/fetch200~transfermarkt-scraper/builds/default).

## Identify the player

Use a verified `player:<ID>` or a reliable Transfermarkt player profile URL. If only a name is known, submit a separate search and use the selected `id` for extraction:

```json
{"inputs":[],"search":["Cristiano Ronaldo"],"searchMatch":"exact","maxSearchResults":50}
```

Start with `exact`; try `contains` if no suitable result appears. `relevance` may include unrelated names. Compare name, nationality, age, position, club and profile URL when available. If multiple candidates remain plausible, ask for a distinguishing detail. A capped result set can hide matches. Free accounts allow up to five queries per run and 50 results per query.

## Extract match log

Replace the example ID with the verified player ID:

```json
{"inputs":["player:8198"],"enrichments":["performance"]}
```

Read `gamePerformance`. Filter by `date`, `seasonId`, `competitionId` or `clubId` after extraction. Use `gameId`, `opponentId`, `isStarting`, `playedMinutes`, `goals` and `assists` when available. Listed matches can include non-appearances. Keep missing stats unavailable. The same enrichment returns `computedSeasonStatistics`, with `matches`, `appearances`, `totals` and `observations` for match-derived groups. The `performance` status count includes both arrays. Count `gamePerformance` entries separately when reporting the size of the match log.

## Check completion

Check the run status and read its default dataset. Inspect the player row's `complete` flag and `enrichmentStatus["performance"]`. Distinguish an explicit `empty` result from errors, partial output and a missing player row. A successful block describes what the source returned. Free accounts can extract up to 25 players per run.

## Control costs

Before starting a run, verify current pricing and remaining Apify credit. Obtain explicit budget approval for paid runs. Set `maxTotalChargeUsd` as a [run option](https://docs.apify.com/api/v2/actors-runs-post) and allow for separate platform costs within the remaining budget across all runs. Saved search matches and player records can incur charges.
