---
name: football-player-lookup
description: 'Identify a footballer on Transfermarkt by name and resolve homonyms.'
---

# Football player lookup

Use the [Fetch200 Transfermarkt Scraper](https://apify.com/fetch200/transfermarkt-scraper) with authenticated Apify API or CLI access. See the [public input schema](https://api.apify.com/v2/actors/fetch200~transfermarkt-scraper/builds/default).

## Search by name

Replace the example name with the user's query:

```json
{"inputs":[],"search":["Cristiano Ronaldo"],"searchMatch":"exact","maxSearchResults":50}
```

Start with `exact`; try `contains` if no suitable result appears. `relevance` may include unrelated names. Compare name, nationality, age, position, club and profile URL when available. If multiple candidates remain plausible, ask for a distinguishing detail. A capped result set can hide matches. Free accounts allow up to five queries per run and 50 results per query.

## Return the match

Read the run's default dataset and use rows with `recordType: "search"`. Return `id`, `name` and `url`, plus `club`, `position`, `age`, `nationality` and `marketValueDisplay` when useful and supplied. Treat a literal "-" in `marketValueDisplay` as unavailable. Give the verified identity or explain what distinguishes the remaining candidates.

Check the run status and available run messages for errors or a spending limit before calling a result empty. Search records are independent of player enrichment.

## Control costs

Before starting a run, verify current pricing and remaining Apify credit. Obtain explicit budget approval for paid runs. Set `maxTotalChargeUsd` as a [run option](https://docs.apify.com/api/v2/actors-runs-post) and allow for separate platform costs within the remaining budget across all runs. Saved search matches and player records can incur charges.
