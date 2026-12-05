---
name: lichess-game-research
description: Research public Lichess game records, player histories, ratings, and tournament broadcasts or PGNs. Use for source-backed chess game research, not cheating accusations, engine coaching, or betting predictions.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# Lichess game research

Use the bundled helper for this skill's documented routes. Set
`CRAWLORA_API_KEY` in the environment; never put a key in a command argument or
URL. Read [reference/endpoints.md](reference/endpoints.md) for exact parameters.

## Find the requested games or event

1. Clarify the public username, game ID, tournament, time window, and any
   requested speed or variant. Use a named account only when it is part of the
   user's request. Keep an export to a small sample unless the user asks for a
   larger period.
2. For a player, use `/lichess/user/games` with the requested public username,
   `since`/`until` epoch-millisecond bounds, and relevant filters. The API
   returns newest-first game records by
   default; keep `max` bounded and preserve the selected filters when following
   a page or date range.
3. For a specific game, use its returned ID with `/lichess/game`. Request PGN,
   clocks, opening, accuracy, or evaluations only when they help answer the
   question. An evaluation is a source field when available, not a new engine
   analysis performed by this skill.
4. For over-the-board events, use `/lichess/broadcasts` for current listings
   or search `/lichess/broadcasts/search`, then resolve the returned broadcast
   and round IDs. Export only the requested round's PGN when game moves are
   needed.

## Report limits

- Keep the source game ID, URL, date, speed, variant, result, and any returned
  rating or opening fields attached to the summary. Distinguish a game sample
  from a complete career or tournament history.
- Lichess ratings are specific to their speed and variant. Do not compare them
  directly with ratings from another platform or infer playing strength from a
  small sample.
- Do not allege cheating, infer intent, or predict match outcomes from moves,
  ratings, or source-provided evaluations. Do not create challenges, play games,
  or change an account.
- Lichess asks API clients to make one request at a time. Keep calls serial; if
  the API returns HTTP 429, wait at least one minute before another Lichess
  request.

```sh
scripts/crawlora.sh /lichess/user/games username="<public_username>" max=10 opening=true
scripts/crawlora.sh /lichess/user/rating-history username="<public_username>"
scripts/crawlora.sh /lichess/broadcasts nb=10
scripts/crawlora.sh /lichess/broadcasts/search q="<tournament_or_federation>"
```
