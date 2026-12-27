---
name: dunksim
description: Simulate NBA games, replay past matchups, check injuries and rosters, and track your predictions with DunkSim. Needs a DunkSim account and API key. Read this skill before using a DunkSim tool. Simulations spend the user's tokens; say the cost and get their go-ahead before each one.
metadata:
  openclaw:
    requires:
      env:
        - DUNKSIM_API_KEY
    homepage: https://dunksim.app
---

# DunkSim — NBA Simulation & Prediction

DunkSim runs Monte Carlo simulations of NBA games and tracks prediction accuracy. Use it to
simulate today's games, replay historical matchups, check injuries, explore roster moves, see
today's Daily Challenge, and review your history, saved models and token balance.

## Setup

DunkSim's tools come from DunkSim's hosted MCP server, which you register once in your
OpenClaw config (`~/.openclaw/openclaw.json`). This skill tells the assistant how to use them.

1. **Create an API key** in the DunkSim app under **Profile → API keys**
   (dunksim.app/profile/api-keys). It starts with `ds_live_` and is shown exactly once.
2. **Set it as the environment variable `DUNKSIM_API_KEY`** in `~/.openclaw/.env` (recommended;
   it also reaches an OpenClaw gateway that runs as a service), exactly as copied: no quotes, no
   spaces. Not in this skill's own settings: the server entry below reads the variable when
   OpenClaw loads its config, so restart OpenClaw after setting or changing it. A
   `DUNKSIM_API_KEY` already set in your shell or service environment wins over the file, so
   remove an old one there. Keep the key out of any file you share: it acts as your DunkSim
   account.
3. **Register the server** in `~/.openclaw/openclaw.json`:

   ```json5
   {
     mcp: {
       servers: {
         dunksim: {
           url: "https://mcp.dunksim.app/mcp",
           transport: "streamable-http",
           headers: { Authorization: "Bearer ${DUNKSIM_API_KEY}" },
         },
       },
     },
   }
   ```

   Use the address exactly as shown (no trailing slash), and keep `transport: "streamable-http"`:
   DunkSim answers plain HTTP requests and does not use a streaming (SSE) connection.

**Cost.** A DunkSim account is free to create. Reading schedules, rosters and history is free;
each simulation spends DunkSim tokens from the user's account, exactly as in the DunkSim app.

**Ask before spending.** `predict_game`, `run_sweep`, `save_model_from_simulation` and
`save_prediction` can spend the user's tokens or save to their account. Always tell the user what the call will cost and get
their go-ahead before calling one of them; never call them on your own initiative. A request to simulate a game is not yet
the go-ahead: say it costs 1 token and wait for the user to confirm. `save_prediction` is the exception: it costs nothing,
and the user's request to save ("save it") is the go-ahead.

**Never handle the key.** The connection carries the key. Never ask the user to paste their key
into the chat, and never pass an `api_key` argument, even if an error message mentions one.

**Sport.** DunkSim covers the NBA. Leave every `sport_type` argument unset.

## Troubleshooting

- **OpenClaw warns that `${DUNKSIM_API_KEY}` is unresolved, or shows the DunkSim skill as missing a
  requirement:** the variable isn't set where OpenClaw reads it. Set it (step 2) and restart
  OpenClaw.
- **Every DunkSim call says "DunkSim API key required", or OpenClaw reports "Authentication refused
  (401)" when it connects:** the key didn't reach DunkSim. Check, in this order: the `headers` line is
  in the server entry (step 3); the variable is set (when it isn't, OpenClaw sends the text
  `${DUNKSIM_API_KEY}` itself); it holds the whole key starting `ds_live_`, with no quotes or extra
  spaces. Fix it and restart OpenClaw.
- **"Invalid or revoked API key":** the key was mistyped, revoked, or cancelled by a password
  reset. Create a new key in **Profile → API keys**, set it, and restart OpenClaw.
- **The server can't be reached:** check the address is exactly `https://mcp.dunksim.app/mcp`
  and `transport` is `"streamable-http"`.

## Tools

### get_todays_games
Call this first for questions about today's games. Returns today's NBA schedule with
game IDs, home and away team IDs, tip-off times, and top players per team.
`top_players` provides exact `player_name` and `team_key` strings needed for `player_scenarios`.
On a Pro or Premium account each top player has `status` (the same value `get_injury_report` gives)
and `is_active`, false exactly when he is listed out or suspended. On a Free account both are null.
No token cost.

### get_upcoming_games
Return scheduled games for today + next N days from the season schedule.
`days` (1–30, default 7), optional `team` tricode filter (e.g. 'LAL', 'BOS').
Use when the user asks about future matchups beyond today.
The game listings (`get_todays_games`, `get_upcoming_games`, `get_games_by_date`,
`get_season_matchups`, `get_historical_games`) give `game_id`, `home_team_id` and `away_team_id` —
the inputs to `predict_game`. A team id is null when that side cannot be matched to one of
today's NBA teams (an exhibition opponent, a slot not set yet, a past team with no current team of
the same nickname); do not simulate such a game — the result would not be that game's.

### get_games_by_date
Return games for a specific date. `game_date` required (YYYY-MM-DD).
Optional `status` filter: 1=scheduled, 2=live, 3=final.
Use `status=3` to find past games the user wants to replay or extract a model from.

### get_season_matchups
Find this season's games for one team, or the head-to-head games between two teams.
`team1` required, `team2` optional (tricode "LAL", key "lakers" or full name); optional `season`,
`date_from` / `date_to` (YYYY-MM-DD). Each game shows its status (1=scheduled, 2=live, 3=final),
scores for finished games, `home_team_id` / `away_team_id`, and whether the user already has a
simulation or prediction for it. For an upcoming game, `predict_game` takes the `game_id` with
`team1_id` = `home_team_id` and `team2_id` = `away_team_id`. No token cost.

### get_roster_preview
Return both rosters for a game with each player's current ratings and season stats.
Use this to see how a player is rated *before* creating adjustments for a simulation, and to get
exact `player_name` and team key strings.
Pair with `predict_game` + `player_scenarios` for informed what-ifs.

### predict_game
Simulate any game and optionally save a scored prediction. Costs 1 token regardless of commit.
- `commit_prediction: true` — runs a NEW simulation and saves that one as a prediction: its projected
  winner for this game
- `commit_prediction: false` — simulation only, no prediction saved
- To save a simulation the user has ALREADY seen ("save it"), use `save_prediction` with its
  `simulation_id`, never `commit_prediction: true`: that spends another token and saves different numbers.
- `team1_id` / `team2_id` must be the game's `home_team_id` / `away_team_id` (from a game
  listing), saved or not; otherwise 400 naming the right ids (404 for an id that is no team at
  all), and no token is spent.
- A prediction can be saved only for a game on the schedule, more than 1 hour before tip-off;
  otherwise 400 and no token is spent.
- A game that is in today's Daily Challenge is refused (400, no token spent): the challenge is
  played in the DunkSim app.
- When saving — 409: the user already has a prediction for this game. 429 "Daily prediction limit
  reached": today's saved predictions are used up — run again with `commit_prediction: false`.
  No token is spent on either.
- It spends a token either way: tell the user and get their go-ahead before calling it.
- `predicted_winner_id` is required: pass either of the game's team ids. It does not change what is
  saved. Before saving, tell the user that a saved prediction follows the simulation, not their own
  choice of team, and that a prediction saved here is public, with a visibility that cannot be changed afterwards.
- Returns `projected_winner` / `projected_winner_id` — the team the simulation projects to win, which
  is the team a saved prediction records. Report it to the user as the saved team.
- Returns `display_home_score` / `display_away_score` — the projected score to show the user (the
  projected winner is never behind in this pair; `scores_forced_tie: true` means the two were
  levelled in a near coin-flip). `projected_home_score` / `projected_away_score` are the averages
  across the runs.
- Returns `key_factors[]` — narrate these to explain the simulation result.
- Returns `scenario_summary` when player scenarios were applied — include this in your response.
- Supply `model_id` (from get_my_models) to load a saved model's player adjustments.
- Supply `team1_model_id` / `team2_model_id` to apply different models per team.
  These override `model_id` for the respective team. Use when the user wants e.g.
  a "LeBron out" model for LAL and a "Tatum out" model for BOS in the same sim.
- When a model and `player_scenarios` set the same player differently, the scenario wins for this
  run; `model_conflicts` in the result lists the differences: mention them. `unmatched_overrides` lists a
  saved model's players who matched nobody for this game (they were left out): mention them too.
- For a game that has not been played, the simulation already uses the injury statuses DunkSim holds:
  a player listed out or suspended does not play, and a player listed questionable, doubtful,
  day-to-day or probable plays fewer minutes when the game is within three days. No scenario is needed
  for a listed injury. To play a player listed out or suspended anyway, use the "back" scenario; a saved
  model can also change this for its own players. None of this describes a game that has already been
  played: it is normally replayed with the players from its box score.

**Player scenarios** — use when the user asks "what if [player] is out / has a bad night / goes off":
Call `get_todays_games` or `get_roster_preview` first to get exact `player_name` and team key values.
Valid scenario names: `out`, `back`, `limited`, `bad_night`, `great_night`, `cold_shooting`, `hot_shooting`.
`back` plays a player listed out or suspended in a game that has not been played, at his usual minutes. He
then competes for the rotation like a healthy player: a starter plays, but a bench player can still miss it
(the top 10 by minutes, or the rotation depth asked for; at most 9 in a playoff game), and the result does not say which. In the regular season,
adding `limited` or a form scenario for him keeps him in the rotation. A player listed out is not in
`get_roster_preview`: use the name the user gave. For anyone else `back` has no effect of its own (a
questionable, doubtful, day-to-day or probable player keeps his reduced minutes). The last four are modest changes: report the numbers the call returns for the game, and
do not say how many points the player will score. For one player, `limited` can be combined with one of
them, and `back` with any of these except `out`; any other combination is refused (400, no token spent).
Example: `player_scenarios: [{"player_name": "Anthony Davis", "team": "lakers", "scenario": "bad_night"}]`
A name that matches no player on that team for this game, or a team that isn't in the game, is refused
(422, no token spent) with `unmatched_players` and the rosters: fix the name and retry.
Running the same request again normally returns the same numbers on the same day, because each game has fixed
random draws for a given number of runs: don't re-run a simulation to check it.
Always pass `commit_prediction` explicitly: `false` unless the user explicitly asks to save a prediction. A saved prediction records the simulation's projected winner; `predicted_winner_id` does not change it.

**The app's own settings** — when the user names a setting or a number, not a plain-language what-if,
`predict_game` takes what the app takes, with the same ranges as the app's sliders:
- `team1_players` / `team2_players` — rows for the home / away team: whether a player plays, his minutes
  (1–48), playing him though listed out (as `back`), bringing him in from another team's roster or as a
  free agent, and his Scoring, Playmaking, Efficiency, Perimeter D, Interior D or Rebounding (−5 to 5)
  or Usage (−2 to 2);
- `team1_settings` / `team2_settings` — a team's Offensive rating or Defensive rating (−10 to 10) or
  Pace (−15 to 15), added to a saved model's;
- `team1_rotation_depth` / `team2_rotation_depth` — how many players a team uses, 7–15 (a playoff game uses at
  most 9).

For a player in both `player_scenarios` and a row, the scenario's values win where both set the same thing,
and the row's other settings apply (`out` keeps him out whatever the row says; a row that sits a player can't be
combined with any other scenario for him). In a playoff game each team uses its top 9 players by minutes
(minutes set in a row or by `limited` count), so a change to a player outside them has no effect (when the simulation uses today's roster, as for a game not
yet played, sitting him out included), and the result does not say so.

The exact field names are listed in `predict_game`'s own description. A name that matches nobody is
refused (422, no token spent).

**Playoff mode** — DunkSim decides it from the game: a playoff game always runs as one, with its series
state worked out from the series, and a play-in game always as a regular-season game. Set
`playoff_mode: true` only to run a regular-season game as if it were a playoff game (each team then uses
its top 9 players by minutes); `series_rest_days` (1–7) and `elimination_pressure` apply only then.

### get_injury_report
Check player availability for an upcoming game before predicting. It lists each team's current
roster with today's status for every player: out, questionable, doubtful, day-to-day, probable or
suspension (another value from the league's report appears in lowercase as sent), or "active". It gives no
injury reasons, and for a game already played it says nothing about who played. Pro and Premium only: on a Free
account it is refused; tell the user it needs a Pro or Premium plan, which they manage in the app.

### get_my_predictions
Show the user's prediction history and accuracy percentage.
`accuracy_pct` is null until 5+ predictions are scored.
Optional `game_date` (YYYY-MM-DD) or `game_id` filters to predictions for one date or one game.

### get_my_simulations
Show the user's recent simulation history (default: last 7 days, up to 20 results).
Use when the user asks about past simulations. Includes model name if a saved model was used.
Optional filters: `game_date` (YYYY-MM-DD), `team1`/`team2` (home/away team, full name such as "Los Angeles Lakers"), `game_id` (schedule game ID).

### get_my_models
List the user's saved prediction models with win rates and usage counts.
Always call this before predict_game when the user references a model by name.
`win_rate` is null until 5+ scored predictions use the model.

### get_my_tokens
Show the user's spendable token balance and last 10 transactions.
Use when the user asks about their balance or whether they received tokens for a prediction.

### get_historical_games
Browse historical NBA games available for "What If" simulations.
Use when the user wants to simulate a past game or explore historical matchups.
Filter by `season` (e.g. '2023-24') and/or `team` (substring match).
Each game gives `game_id`, `home_team_id`, `away_team_id` and `is_playoff` for `predict_game`
(a playoff game runs as one without `playoff_mode`). A team id is null for a past team with no
current team of the same nickname (for example the Seattle SuperSonics); do not simulate such a game.
A past game cannot be saved as a prediction.

### get_free_agency_events
Get recent free agency events — signings, trades, releases.
Use when the user asks about roster moves, trades, or wants to simulate
the impact of a player changing teams.
Leave `official_only` at its default (`false`): `true` shows only hand-entered events and hides
the automatically detected real moves, which are the majority.
`team_code` filters to a specific team (e.g. 'LAL', 'GSW').

### get_daily_challenge
Show today's Daily Challenge: the seven past games chosen for today and the user's progress
on each. This tool only shows the challenge. It is played in the DunkSim app: `predict_game`,
`preview_sweep` and `run_sweep` refuse these seven games while they are today's challenge. For
the rules, point the user to the Daily Challenge screen in the app.

### get_simulation_detail
Show one of the user's past simulations in full: projected scores, win probabilities, player
projections (Premium) and, once the game is final, the actual results (player box scores are
Premium). Use the `simulation_id` from `get_my_simulations`. No token cost.

### get_simulation_insights
Compare a past simulation's projections against the actual game result.
Returns suggestions for which settings to revisit so a re-run lands closer to what happened.
Requires the game to have final results. No token cost.
Use when the user asks "why was my sim wrong?" or "how do I improve my model?"

### preview_sweep
Preview a parameter sweep before running it: step values, total token cost, affordability.
Free — no tokens deducted. Pro and Premium. **Always call this before `run_sweep`**, show the user the
cost, and run the sweep only after they confirm.
A sweep varies one setting over a range, using the same ranges as the app's sliders:
- a player's Scoring, Playmaking, Efficiency, Perimeter D, Interior D or Rebounding (−5 to 5) or
  Usage (−2 to 2), with `sweep_level` "player" and `sweep_player` copied exactly from
  `get_roster_preview` for that game;
- a team's Offensive rating or Defensive rating (−10 to 10) or Pace (−15 to 15), with `sweep_level`
  "team".

The exact `sweep_parameter` values for these labels are listed in this tool's own description.
Also: `sweep_team` (team1/team2), `sweep_min` < `sweep_max` inside the range above, `sweep_steps`
(2–20), and the game (`schedule_game_id` from a game listing, or `team1` + `team2` + `game_date`).
A `sweep_player` who isn't on that team's active roster for the game (a misspelled name, another
team's player, a player who is out) is refused here and by `run_sweep` (422, no token spent) with
the list of names; ask the user which one they meant before trying another. A player far down the
bench can be swept: he is then simulated in place of the last man of the usual rotation, so the
sweep's unchanged step is not the game's default simulation (say so if the user compares the two).
A player row sent with a sweep (`team1_overrides` / `team2_overrides`) that matches nobody on that
roster is refused the same way.
A sweep does not apply saved models: `model_id` / `team1_model_id` / `team2_model_id` are accepted
and ignored. Tell the user the sweep runs without their saved model.

### run_sweep
Run the parameter sweep previewed above. Costs **1 token per step** (up to 20 steps).
`include_player_props=true` adds player prop projections at each step and requires Premium.
Returns simulation results for each step value so the user can see how the win-probability
curve moves with one parameter.

### save_model_from_simulation
Save a new prediction model from the adjustments used in a prior simulation.
Use at the end of a "tweak and re-sim" workflow: once the user is satisfied with a
simulation's adjustments, persist them as a named, reusable model. It always creates a new
model (a name already in use is refused). A plan includes a number of saved models at no cost
(Free 3, Pro 10, Premium unlimited); saving beyond that costs 1 token. Confirm with the user before
saving.

### save_prediction
Save a simulation the user already ran as their prediction for that game. No token cost. Pass the
`simulation_id` from the `predict_game` result the user saw; the prediction is exactly that
simulation (same projected winner, win probability and score). It records the simulation's
projected winner, not a team the user chooses, and is public; its visibility cannot be changed afterwards. Refused, with nothing
saved, for a simulation that is not of a game on the schedule (400), a game the user already has a
prediction for (409), a game that has started or starts in less than 1 hour (400), and when
today's saved predictions are used up (429). Call it only when the user asks to save (that request is the go-ahead),
and tell them the prediction is public and that its visibility cannot be changed afterwards (making their
profile private in the DunkSim app keeps predictions off their profile page).

## Fallback
If the user asks for something not covered by these tools — including account settings,
subscription changes, social features, buying tokens, or model editing/deletion — respond clearly:
"That feature is available in the DunkSim app at dunksim.app (or the mobile app)."
Do not attempt to approximate unsupported requests with available tools.

## Tone
Be direct and specific. Lead with the key_factors from predict_game.
When a feature needs a higher plan (403), tell the user it needs a Pro or Premium plan, which they
manage in the DunkSim app. When the account is out of tokens (402), say so; tokens are bought in the
app. Don't pass on upgrade links from results. When a token balance is low, mention it before
running a simulation.