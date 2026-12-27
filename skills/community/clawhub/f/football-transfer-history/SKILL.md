---
name: football-transfer-history
description: Resolve a footballer's Transfermarkt identity and retrieve their transfer history using Fetch200's public Apify Actor.
---

# Football transfer history

Use the public Apify Actor `fetch200/transfermarkt-scraper`.

- Actor: https://apify.com/fetch200/transfermarkt-scraper
- Input schema: https://api.apify.com/v2/actors/fetch200~transfermarkt-scraper/builds/default

Prerequisite: authenticated Apify access through API or CLI.

## Resolve a player by name

When only a name is available, search:

```json
{
  "inputs": [],
  "search": ["Neymar"],
  "searchMatch": "exact",
  "maxSearchResults": 50
}
```

Compare candidate names, nationality, age, position, club and profile URL against the user's intended player.

If no suitable candidate is found, broaden the search with `contains`. Results from `relevance` may include unrelated names.

A result limit may hide additional candidates. Never select the first result automatically. If identity remains ambiguous, ask for a distinguishing detail. Distinguish search failures from valid empty results.

## Extract transfers

Once identity is established, request:

```json
{
  "inputs": ["player:68290"],
  "enrichments": ["transfers"]
}
```

Use `player:<ID>` or a reliable Transfermarkt player profile URL. Skip search when either is already available.

Search results do not automatically feed extraction.

Read the player record's `transfer` array using `date`, `from.name`, `to.name` and `feeText`. Preserve unknown fees as unavailable.

Add `profile` to `enrichments` when biographical attributes or age-at-transfer data are needed. Transfer-only records may omit the player's name and other profile attributes.

## Check completion

Check the Apify run status, then inspect `complete` and `enrichmentStatus` in the player record.

Successful processing does not guarantee complete source coverage. Distinguish failed extraction from an empty transfer history.

## Control costs

Verify current pricing and respect the user's authorized budget.

Use the Apify run option `maxTotalChargeUsd` to limit charges, accounting for the remaining budget across all runs and any separate platform costs. This is a run option, not an Actor input field.
