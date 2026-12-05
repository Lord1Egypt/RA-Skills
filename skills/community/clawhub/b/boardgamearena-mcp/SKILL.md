---
name: boardgamearena-mcp
description: This skill should be used when the user asks about their Board Game Arena (boardgamearena.com, BGA) games through the boardgamearena-mcp server's bga_* tools. Triggers on "my BGA games", "Board Game Arena", "is it my turn", "Can't Stop", "Pickomino", "Downforce", "6 nimmt!", or a BGA table link.
---

# Board Game Arena (boardgamearena-mcp)

Access to the user's Board Game Arena account: the server signs in with
BGA_USERNAME / BGA_PASSWORD when they are set (the default), and otherwise uses
their signed-in browser tab (ContextMint Bridge + fetchproxy).

**Ranked play:** outside assistance in RANKED Board Game Arena games breaks BGA's
rules. Use advice and move tools only at friendly / unranked tables, and say so
when a table is ranked.

## Start here

- **Something broken?** `bga_healthcheck` says which hop failed: the BGA sign-in
  (a rejected password is not retried: fix the variables and restart), or, in bridge
  mode, the bridge or the extension pairing (it prints the pair code to approve).
- **Which games need me?** `bga_list_tables` — your tables in play, whether each
  is ranked, and whose turn it is (`turn`: yours / waiting / everyone / unknown).
- **What is going on at a table?** `bga_get_game_state {table_id}` — the current
  state by name, the choices on offer (`state.args`), whose turn, scores, and the
  game's own fields under `game_data` (when they pass 20,000 chars, an outline in
  `game_data_outline`: read a part with `bga_game_data {table_id, path}`). `bga_get_table` for the table record;
  `bga_get_history` for the game log as text (`last` = newest N moves).

## Can't Stop

- `bga_cantstop_advise {table_id, dice?}` — the board per column (steps climbed,
  neutral climbers, opponents, who won it), the exact chance the next roll busts
  (all 1296 rolls), and for the current state: the dice choices ranked best
  first (diceChoice), continue or stop with the one-roll expectation and the
  rule of 28 (continueChoice), or that the roll is a bust (failConfirm).
  `dice` ranks a what-if roll.
- Moves, each confirm-gated (preview, then repeat with `confirmToken`), on your
  turn and in the matching state only: `bga_cantstop_choose_dice {combo_id,
  combo_side}`, `bga_cantstop_continue {choice: "continue"|"stop"}`,
  `bga_cantstop_confirm_bust`. The preview says whether the table is ranked.
  Dice choices and continue / stop are live-verified (a whole game, 2026-12-01);
  confirming a bust is not yet.
  An `unknown` status means the move may have been played: re-read, don't resend.
- **Play a whole game (unranked tables only):** loop `bga_wait_for_turn
  {table_id}` → `bga_cantstop_play_recommended {table_id}` (preview, then repeat
  with `confirmToken`) until `bga_wait_for_turn` reports `ended`. Autoplay is
  refused on ranked tables and when the ranked flag is unknown.

## Pickomino

- `bga_pickomino_advise {roll?, kept, grill, opponent_tops?, my_top?}` — exact
  maths, no table read: faces 1-6 with 6 = worm (worth 5). With a roll, every
  face you may keep (all dice of a face not kept yet) ranked by expected worms,
  and whether to stop or roll on after; without one, stop now (which tile) or
  roll again, with the next roll's bust chance. A worm is needed to take a tile;
  a bust costs your top tile. Give the position from `bga_get_game_state`.
- Moves, confirm-gated, on your turn (live-verified): `bga_pickomino_roll`,
  `bga_pickomino_take_die {die}` (the face, 6 = worm), `bga_pickomino_take_tile
  {from, pid}` (a grill tile: `from` = the tile, `pid` = 0; a steal: `from` = the
  owner's position after yours, 1 = next seat, `pid` = their id). `lastop` is read
  from the table unless given.
- **Play a whole game (unranked tables only):** loop `bga_wait_for_turn
  {table_id}` → `bga_pickomino_play_recommended {table_id}` (preview, then repeat
  with `confirmToken`). The position is read from the game itself.

## Downforce

- Confirm-gated moves, ids passed raw (read them from `bga_get_game_state`):
  `bga_downforce_bid {card | pass: true}`, `bga_downforce_play_speed_card
  {card_id}`, `bga_downforce_move_car {color, destination, use_best?}`,
  `bga_downforce_decline_move`, `bga_downforce_choose {choice: power |
  joker_color | bet_color | color_to_remove | movement_order, value}`.
- A speed card is named by its **`type_arg`** in gamedatas `hand` (the key of
  `speed_cards`), not its card id. `moveCar`'s state args list `paths`: the
  destination is a path's last space.
- Live-verified: bid / pass, speed card, move car, joker and bet colours. The
  other choices and the decline keep the "not yet live-verified" caveat.

## 6 nimmt! (`sechsnimmt`)

- `bga_sechsnimmt_advise {hand, rows, players, seen?}` — pure maths, no table
  read: each card in your hand ranked by the bullheads it is expected to take
  this turn (certain as a row's sixth card or below every row; otherwise the
  chance enough opponent cards land in front of it). Standard rules only.
- Moves, confirm-gated: `bga_sechsnimmt_play_card {card}` (the card's number;
  the tool sends its card id), `bga_sechsnimmt_take_row {row}` (1-4).
- Whole turns: `bga_wait_for_turn {table_id}` → `bga_sechsnimmt_play_recommended
  {table_id}` (preview, then repeat with `confirmToken`). Refused on ranked tables
  and in the professional variant's row choice. Playing a card and taking a row
  are live-verified (a whole game, 2026-12-01).

## Any game

Any BGA game can be played with four generic tools; prefer the typed tools where
a game has them.

1. `bga_game_rules {table_id}` — learn the game first: what it is, its ratings,
   this table's settings (each with what it means; they change the rules), the
   rules summary and strategy tips from the BGA wiki as text (`section` reads one
   part; the headings are listed), and the most-liked rulebooks and videos.
   **Read it before the first move and find the rule that punishes you** — the
   one a greedy move breaks. In Heat it is the corner limit: crossing a corner
   faster than its limit costs Heat, and with none left the car spins out (back,
   gear 1, more Stress). A player who maximises speed every turn never finishes;
   plan every move against what that rule costs, and look a turn ahead.
   Then find the data that rule needs. `bga_game_data {table_id}` outlines the
   game's own data (board, circuit, pieces, your private hand) and `path` reads
   any part in full: in Heat, `circuitDatas.corners` gives each corner's `speed`
   limit and its `sector` (the cells up to the next corner), and
   `constructors.<n>` gives each car's `gear`, `engine` (Heat left) and
   `distanceToCorner`. When a field's meaning is unclear,
   `bga_search_game_code {table_id, query}` shows how the game's own code uses it.
2. `bga_get_game_state {table_id}` — what is on offer now: the state, its
   `prompt`, `possibleactions` and `args` (where the choices are, e.g. card ids).
   Where several players act at once it lists `still_to_act`; at a hot-seat table
   it reads as the seat to act (`viewing_as`) so that seat's private hand is there.
3. `bga_game_actions {table_id}` — how the game's own client code sends each of
   those actions: the argument names, which are JSON strings, and the code around
   the call. When the call sits in a small method (`actChooseSpeed(e,t){…}`),
   `via.callers` shows where it is called, which is where the values come from.
4. `bga_perform_action {table_id, action, args}` — send it (confirm-gated). BGA
   refuses a wrong move with a message and plays nothing: read it, fix, retry.

For the games this MCP knows (Can't Stop, Pickomino, Downforce, 6 nimmt!) the
same tools carry what was learned by playing them: `bga_get_game_state` adds
`game_view` (the decoded position, notes, the typed tools), `bga_game_actions`
marks each action's `known` live-verified arguments, and `bga_perform_action`
checks them and fills in what the table holds. `bga_play_recommended {table_id}`
plays the advisor's move at any game with one (Can't Stop, Pickomino, 6 nimmt!, Heat);
the per-game `*_play_recommended` tools do the same for their own game.

Heat (`heat`) was played this way end to end on 2026-12-01: `actPlan
{cardIds: "[27,29]"}`, `actChooseSpeed {speed: 9, choice: "{\"27\":4,\"29\":5}"}`,
`actReact {symbol: "cooldown", entries: "[\"gear\"]", n: 1}`, `actPassReact`,
`actSlipstream {speed}`, `actCheckCorner`, `actDiscard {cardIds: "[]"}`.

The request format is live-verified, but every Pickomino, Downforce and generic
action name and argument comes from the games' own client code, NOT yet
live-verified: make the first one at an unranked table and check the game page after.

## In context groups

All tools are in the `work` group. The canonical read is `bga_list_tables`
(what's new — which games are waiting on you; no subject), with `view: "brief"`
answering one line per table. A compound ask ("…and is it my turn anywhere?")
reaches this MCP through the group's intent call, not by name. In bridge mode, when
the paired browser is closed or signed out, the group answers that the browser is
needed; in direct mode no browser is involved.
