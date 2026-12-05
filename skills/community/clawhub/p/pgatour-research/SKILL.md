---
name: pgatour-research
description: Research PGA Tour schedules, fields, tee times, leaderboards, player records, and hole-by-hole scoring with Crawlora's public PGA Tour data. Use for golf-tour research, not betting or ticket purchases.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# PGA Tour research

Build a sourced tournament, player, stat, or season brief with the routes in
[`reference/endpoints.md`](reference/endpoints.md). The tools cover the PGA
Tour, PGA Tour Champions, Korn Ferry Tour, and PGA Tour Americas where each
endpoint supports those tours. The official [PGA Tour schedule](https://www.pgatour.com/schedule)
is a useful public source for tournament naming and presentation context.

## Resolve tour, season, and event IDs

- `pgatour_schedule_seasons` lists the valid seasons for a tour. Then use
  `pgatour_schedule` to get its season label, tournament IDs, dates, and
  statuses. A printed season label such as `2022-2023` is source text; do not
  turn it into a guessed calendar-year range.
- For the main-tour event-tab routes, start with `pgatour_tournament_links`
  and carry its exact `year`, `slug`, and full ID together. It also identifies
  scheduled events with no published canonical link; never manufacture a slug
  from a tournament name.
- Tournament and player IDs are source keys. Preserve leading zeroes and full
  string IDs such as `R2026002`; do not cast them to numbers or transfer IDs
  between tour contexts.

## Build an event brief

- Use `pgatour_tournament_overview` for event context and course/history,
  `pgatour_tournament_field` for field and alternate lists, and
  `pgatour_tournament_tee_times` for published groups, rounds, and times. A
  field is not the leaderboard row set. Tee-time support is limited to the
  main-tour event tabs.
- Prefer `pgatour_tournament_leaderboard` with the full tournament ID for a
  chosen current or past event. `pgatour_leaderboard` returns the website's
  default tournament for the selected tour; it may be a previously published
  event, so do not describe it as live without checking its status and
  retrieval time.
- Add `pgatour_hole_by_hole`, `pgatour_scorecard`, `pgatour_scorecard_stats`,
  or `pgatour_shot_details` only when the question needs that detail. Use
  `pgatour_player_results` to discover a player's tournament ID before reading
  the player's scorecard; shot details also require a round from that card.
- `pgatour_tournament_past_results` follows the source's default historical
  results ID, which may resolve to a prior season. Preserve the resolved ID
  and returned seasons instead of assuming the requested year is the result
  year.

## Research players, stats, and standings

- Use `pgatour_players` to discover IDs, then `pgatour_player` and
  `pgatour_player_career` for profile and career context. The directory can
  include inactive players and is not paged or deduplicated across tours.
- For player results, stats, priority rankings, or cup standings, discover the
  source's selector options first. A selector that is not echoed as selected
  may have silently fallen back to the current/default season; treat that as
  a failed selection and don't report it as the requested year.
- For tour-wide statistics, use `pgatour_stats` to find a stat ID, then
  `pgatour_stat_options` and `pgatour_stat_detail` for the source's seasons and
  views. Preserve the native stat ID and display season.
- Keep FedExCup, signature-event, priority, season-stat, and ordinary
  tournament leaderboards as separate source tables. Do not merge their ranks,
  point units, or eligibility rules or infer a winner from projected rows.
- `pgatour_tournament_broadcast` reports the regional coverage the source
  publishes; it is not a worldwide availability promise and does not return
  direct stream URLs. `pgatour_tournament_weather` returns source display
  values; do not convert or aggregate them locally.

## Deliverable

Label each table as a schedule, field, tee time, tournament result, default
leaderboard snapshot, player record, stat table, or projected standings view.
Include tour, season label, tournament ID, round, retrieval time, source status,
and units or display strings as relevant. Cite the supporting endpoint or
public source. State missing or unpublished data as unavailable; do not invent
results or turn statistics into betting advice, picks, or performance claims.

## Calling the API

```sh
# Discover tour-specific seasons, then list a selected tour's schedule
scripts/crawlora.sh /pgatour/schedule/seasons tour=R | jq '.'
scripts/crawlora.sh /pgatour/schedule tour=R | jq '.'

# Discover a canonical tournament context, then inspect its field and overview
scripts/crawlora.sh /pgatour/tournament-links | jq '.'
scripts/crawlora.sh /pgatour/tournaments/<year>/<slug>/<id>/field | jq '.'

# Use a full tournament ID from the schedule for an event leaderboard
scripts/crawlora.sh /pgatour/tournament-leaderboard tournament_id=<full-id> | jq '.'
```

Use the bundled `scripts/crawlora.sh` helper for requests; it keeps the API
key out of command-line arguments. The helper accepts only this skill's
documented GET routes.
