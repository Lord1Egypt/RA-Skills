---
name: esports-tournament-research
description: Research esports tournament schedules, brackets, match results, teams, and public player statistics through Crawlora's BO3.gg and LoL Esports endpoints. Use for a named game or competition; use gaming-research for game storefronts, prices, or player counts.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# Esports tournament research

Build a source-grounded snapshot of a tournament, team, or player's competitive results. Keep each game's source metrics in their own context; this skill does not predict match outcomes or give betting advice.

## Choose the scope

Ask for the game, competition or team, date range, and whether the user wants upcoming events, completed results, bracket progress, or player performance when these are not clear. Start with one competition or a small date range. BO3 covers CS2, Valorant, League of Legends, Dota 2, Rainbow Six Siege, and Mobile Legends; the player leaderboard endpoint is CS2-only. LoL Esports endpoints cover League of Legends.

## Build the evidence

1. For BO3, discover tournaments with `/bo3/tournaments` and filter by game, status, tier, event type, and sort. Use `/bo3/match-history` for a bounded event list. Follow a returned match slug or id to `/bo3/match`, `/bo3/match-games`, or `/bo3/match-players` only when that detail answers the request.
2. For League of Legends, resolve league ids with `/lolesports/leagues`, then discover a league's tournaments and dates with `/lolesports/tournaments`. Use `/lolesports/schedule` for matches around the current date, `/lolesports/standings` for stage and bracket context, and `/lolesports/completed-events` for completed match records. Follow a returned match id to `/lolesports/event`; use its game ids with `/lolesports/game-details` for player frames.
3. For BO3 team comparisons, use `/bo3/team-stats` with the same `kind`, `from`, and `to` window for both teams. Use `/bo3/team-rankings` for a dated regional or worldwide snapshot. For CS2 player comparisons, use `/bo3/player-leaderboard` with one date window, stat, order, and tier; use `/bo3/player-stats` for a specific player.
4. Use the bundled helper for every request. Resolve IDs and slugs from returned records; verify the game, tournament, participants, date, and status before combining details. Follow pagination only as far as needed.

## Explain the limits

- State the game, source, competition, retrieval time, date window, status, and sample size. Distinguish completed results from upcoming or live snapshots.
- BO3's player leaderboard is CS2-only. BO3 rankings can be official Valve rankings on supported official ranking dates; otherwise they are BO3.gg rankings. Preserve the returned ranking source.
- LoL schedule data is centered around the current date. A missing tournament row or game statistic is unknown or unavailable, not zero.
- Keep provider metrics separate across games and sources. Do not imply a single cross-game definition for rating, kills, rounds, economy, or ranking.
- Treat tournament samples and short windows as descriptive, not representative of a full season or evidence of future performance. Keep source predictions separate from observed results.
- Riot's separate Open Access portal may require its own account and API key. This workflow uses Crawlora endpoints and does not sign in to or call that portal.

## Example requests

~~~sh
scripts/crawlora.sh /bo3/tournaments game=cs2 status=finished sort=newest limit=10 offset=0
scripts/crawlora.sh /bo3/match-history game=cs2 from=2026-11-01 to=2026-12-02 status=finished tier=s limit=20
scripts/crawlora.sh /bo3/team-stats slug=vitality kind=general from=2026-11-01 to=2026-12-02
scripts/crawlora.sh /bo3/player-leaderboard sort=rating order=desc limit=10 offset=0
scripts/crawlora.sh /lolesports/leagues hl=en-US
scripts/crawlora.sh /lolesports/tournaments league_id="<league_id>" hl=en-US
scripts/crawlora.sh /lolesports/standings tournament_id="<tournament_id>" rounds=true hl=en-US
~~~

Use [`reference/endpoints.md`](reference/endpoints.md) for the generated parameters of the endpoints selected for this workflow. The helper reads `CRAWLORA_API_KEY` from the environment and sends it in the authorization header.
