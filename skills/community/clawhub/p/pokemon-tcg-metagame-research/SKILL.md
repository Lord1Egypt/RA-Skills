---
name: pokemon-tcg-metagame-research
description: Research public Pokémon TCG tournament results, deck archetypes, and representative decklists. Use for current metagame context or event comparisons; not for card prices, authenticity, or purchase advice.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# Pokémon TCG metagame research

Build a sourced, sample-aware picture of competitive Pokémon TCG decks from Limitless tournament results. This skill focuses on what placed, how common archetypes were in the observed field, and what representative lists contained. It does not estimate card value or guarantee tournament results.

## Choose the evidence scope

Ask whether the user means tabletop Pokémon TCG or Pokémon TCG Pocket. Confirm the format or rotation, region, date window, event type, and whether they want premier events, online tournaments, or both. Keep tabletop and Pocket results separate.

If the user asks whether a card is currently legal, check the current official Pokémon TCG rules and rotation information as a separate source. Limitless filter values are useful for finding its recorded formats, but do not treat them as an official legality ruling.

## Find the metagame

1. Use /limitless/filters to discover the current premier-event time windows, types, formats, regions, and divisions. Do not guess a rotation code.
2. Use /limitless/tournaments for completed premier events. Start with a recent window and a small page. Narrow by format, region, or event type before following another page.
3. Use /limitless/tournament/statistics for one event's archetype counts, shares, and placement context. Use /limitless/tournament for final standings and its decklist identifiers.
4. For broader tournament results, use /limitless/decks and /limitless/decklists with the same format, time window, and region. Compare the source's selected ranking basis, such as championship points, top cuts, wins, or newest results. If variants are combined or split, state which view you used.
5. For an online PTCG or Pocket comparison, first call /limitless/online/metagame/filters with the game and desired format. Then pass the returned format and, when relevant, the returned set window and rotation to /limitless/online/metagame. Use /limitless/online/tournaments to identify the observed tournament count and date range.
6. Fetch a few representative lists with /limitless/decklist. Use /limitless/deck or /limitless/deck/cards to inspect the source's archetype variants and average card counts. Keep card-price fields out of this report; use collectibles-market-research for market evidence.

## Report the limits

- State the game, format/rotation, region, event or online source, date range, retrieval time, and number of events, players, matches, or decklists observed when returned.
- Keep event field share, placement, championship points, and online win rate as separate measures. State the source denominator and sample size; a small event sample is not the whole metagame. Preserve any coverage note that limits an event table to a phase or top cut instead of implying full-event coverage.
- Treat Limitless archetype labels and format values as its own classifications. Do not infer official legality, matchup odds, tournament outcomes, or a guaranteed “best deck” from rankings.
- Link representative source events and decklists. Keep player names and results attributed to the public source; do not use the data to contact players.
- Do not advise betting or buying cards, authenticate cards, or forecast prices. This skill reads public tournament data and does not register, enter, or play in tournaments.

## Examples

~~~sh
scripts/crawlora.sh /limitless/filters
scripts/crawlora.sh /limitless/tournaments time=3months type=regional format=standard region=na per_page=25
scripts/crawlora.sh /limitless/tournament/statistics id="<tournament_id>" division=masters
scripts/crawlora.sh /limitless/tournament id="<tournament_id>"
scripts/crawlora.sh /limitless/decks time=3months format=standard region=na rank=points page=1 per_page=25
scripts/crawlora.sh /limitless/decklists time=3months format=standard region=na sort=rank page=1 per_page=25
scripts/crawlora.sh /limitless/online/metagame/filters game=PTCG format=standard
scripts/crawlora.sh /limitless/online/metagame game=PTCG format="<returned_format>" set="<returned_set>" rotation="<returned_rotation>" combine=true
scripts/crawlora.sh /limitless/online/metagame game=POCKET format=standard combine=true
~~~

Use the bundled helper only. It sends the Crawlora key to the Crawlora API; it does not send the key to Limitless.
