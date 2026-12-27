---
name: football-player-profile
description: 'Retrieve a footballer''s Transfermarkt profile, current club and reported contract details.'
---

# Football player profile

Use the [Fetch200 Transfermarkt Scraper](https://apify.com/fetch200/transfermarkt-scraper) with authenticated Apify API or CLI access. See the [public input schema](https://api.apify.com/v2/actors/fetch200~transfermarkt-scraper/builds/default).

## Identify the player

Use a verified `player:<ID>` or a reliable Transfermarkt player profile URL. If only a name is known, submit a separate search and use the selected `id` for extraction:

```json
{"inputs":[],"search":["Cristiano Ronaldo"],"searchMatch":"exact","maxSearchResults":50}
```

Start with `exact`; try `contains` if no suitable result appears. `relevance` may include unrelated names. Compare name, nationality, age, position, club and profile URL when available. If multiple candidates remain plausible, ask for a distinguishing detail. A capped result set can hide matches. Free accounts allow up to five queries per run and 50 results per query.

## Extract the profile

Replace the example ID with the verified player ID:

```json
{"inputs":["player:8198"],"enrichments":["profile"]}
```

Read the `player` row's `id`, `profile.name`, `profile.lifeDates.dateOfBirth`, `profile.attributes.position.name`, `profile.attributes.heightMeters`, `profile.attributes.contractUntil`, `clubName` and `nationalityName` when present. Use `profile.clubAssignments` for reported affiliations and `marketValueDisplay` for the displayed current valuation. If the nationality name is absent, use `nationalityId` when supplied and leave the name unavailable unless independently verified. Keep other missing attributes unavailable. Club assignments and contract dates do not reliably establish loan status or loan expiry.

## Check completion

Check the run status and read its default dataset. Inspect the player row's `complete` flag and `enrichmentStatus["profile"]`. Distinguish an explicit `empty` result from errors, partial output and a missing player row. A successful block describes what the source returned. Free accounts can extract up to 25 players per run.

## Control costs

Before starting a run, verify current pricing and remaining Apify credit. Obtain explicit budget approval for paid runs. Set `maxTotalChargeUsd` as a [run option](https://docs.apify.com/api/v2/actors-runs-post) and allow for separate platform costs within the remaining budget across all runs. Saved search matches and player records can incur charges.
