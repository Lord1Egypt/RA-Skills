# Board Game Arena requests

All reads were verified live on 2026-12-01 through the signed-in tab (fixtures:
`docs/recon/cantstop-gamedatas.json`, `docs/recon/cantstop-history.json` in the
boardgamearena-mcp repo). Moves: the request format and Can't Stop's dice / continue actions are
**live-verified** (a whole game, 2026-12-01); the other actions come from
client code only — see the end. Paths are relative to `https://boardgamearena.com/`; the `bga_*` functions
are in `scripts/bga.sh`.

## Session: request token and user id

Any signed-in HTML page embeds `requestToken: '<15 alnum chars>'` and
`'user_id': '<digits>'` in inline script. A signed-out page has no token. Every XHR
sends the token as `X-Request-Token` plus `X-Requested-With: XMLHttpRequest`.
Without the helper:

```sh
PAGE="$(fpx get https://boardgamearena.com/gameinprogress -p bga)"
TOKEN="$(printf '%s' "$PAGE" | grep -oE "requestToken['\"]?[[:space:]]*:[[:space:]]*['\"][A-Za-z0-9]+" | grep -oE '[A-Za-z0-9]+$')"
ME="$(printf '%s' "$PAGE" | grep -oE "(^|[^A-Za-z0-9_])['\"]?user_id['\"]?[[:space:]]*:[[:space:]]*['\"]?[0-9]+" | head -n 1 | grep -oE '[0-9]+$')"
fpx get "https://boardgamearena.com/table/table/tableinfos.html?id=812345678" -p bga \
  -H "X-Request-Token: $TOKEN" -H 'X-Requested-With: XMLHttpRequest'
```

Never print the token. `bga_init` does the same and exports `BGA_TOKEN` / `BGA_USER_ID`.

## Envelope

Success: `{"status": 1, "data": …}`. Failure: `{"status": "0", "error": "…"}` — treat
any status other than 1 as an error and show `error`. PHP sends an empty map as `[]`
and a map keyed exactly `0..n-1` as a list, so `data.tables` may be `[]` and a Can't
Stop column may be `["8"]` (meaning `{"0": "8"}`); `to_entries` handles both.

## Your tables

`GET tablemanager/tablemanager/tableinfos.html?playersfilter=<me>&status=play` →
`data.tables` (keyed by table id) + `data.tableorder`. Always pass `status` — without
it BGA times out.

```sh
bga_tables | jq '[.data.tableorder[]? as $id | .data.tables[($id | tostring)] | select(. != null) | {
  id, game: .game_name, status, ranked: (.unranked == "0"), progression,
  players: [.players | to_entries[] | {id: .key, name: .value.fullname, seat: .value.table_order}],
  page: "https://boardgamearena.com/\(.gameserver)/\(.game_name)?table=\(.id)"}]'
```

Table record fields: `id, game_name, game_id, status ("setup"|"play"|"archive"…),
gameserver, unranked ("0" = ranked), max_player, players{id: {fullname, table_order}},
options, progression`. Whose turn is not in the record — read it from the game state.

## One table

`GET table/table/tableinfos.html?id=<id>` → `data` = the table record, plus
`result.endgame_reason` once archived (e.g. `didntstart_players_left`).

```sh
bga_table 812345678 | jq '.data | {id, game: .game_name, status, ranked: (.unranked == "0"), gameserver, progression, ended: .result.endgame_reason}'
```

The game page a person opens is `https://boardgamearena.com/<gameserver>/<game_name>?table=<id>`
(on the wrong game server it is an error page).

## Game state

`GET <gameserver>/<game>/<game>/gamedatas.html?table=<id>` → `data.data` = gamedatas:
`players{id: {player_id, score, color, name, zombie, eliminated}}`, `playerorder`,
`gamestate{id, name?, active_player, args}`, `gamestates{id: {name, type,
possibleactions, transitions}}`, `notifications{last_packet_id, move_nbr}`, plus the
game's own fields. `gamestate.name` is null — map `gamestate.id` through `gamestates`.

```sh
bga_gamedatas 812345678 | jq --arg me "$BGA_USER_ID" '.data.data as $d
  | ($d.gamestates[($d.gamestate.id | tostring)]) as $st
  | {state: $st.name, type: $st.type, possible: $st.possibleactions,
     active_player: $d.gamestate.active_player, my_turn: ($d.gamestate.active_player == $me),
     args: $d.gamestate.args, order: $d.playerorder,
     players: [$d.players[] | {id: .player_id, name, score, color}]}'
```

`$BGA_USER_ID` is set by `bga_init` in the current shell (see SKILL.md: a `bga_*` call
on the left of a pipe runs in a subshell and sets nothing). `gamestate.args` is `[]`
outside states that offer choices. A state `type` of
`multipleactiveplayer` means several players act at once; `game` / `manager` states
are BGA's own transitions (nobody to act).

### Can't Stop (`cantstop`, game id 11) — state verified live

States: `diceChoice` (5, args `{dice: [4 ints], possibleMoves: [3 pairings]}`),
`continueChoice` (3), `failConfirm` (8), plus `diceRoll` 10, `saveProgress` 4,
`endTurn` 7, `nextPlayer` 2, `gameEnd` 99. `possibleMoves[i]` =
`{"0": {move, dice: [a, b]}, "1": {move, dice: [c, d]}, both}` — the column is the sum
of a pair; `both: true` is one option sent as side 0, otherwise each side with
`move: true` is its own option.

`columns` = `{column: {playerId | "0": height}}`; key `"0"` is this turn's neutral
climbers. Height counts DOWN to the top: **steps = length − height**, height 0 = the
column is won. `required_column_count` (3) columns win the game.

```sh
bga_gamedatas 812345678 | jq '.data.data as $d
  | {"2":3,"3":5,"4":7,"5":9,"6":11,"7":13,"8":11,"9":9,"10":7,"11":5,"12":3} as $len
  | (if ($d.gamestate.args | type) == "object" then $d.gamestate.args else {} end) as $a
  | {to_win: $d.required_column_count, dice: $a.dice, options: $a.possibleMoves,
     columns: [$d.columns | to_entries[] | .key as $c
       | {column: ($c | tonumber), length: $len[$c],
          steps: (.value | to_entries | map({key: (.key | tostring), value: ($len[$c] - (.value | tonumber))}) | from_entries)}]}'
```

`steps` is keyed by player id (`"0"` = neutral climbers).

### Pickomino (`pickomino`, 2437)

No board in gamedatas: `.data.data.op` is an operation log the client replays
(formats in the repo's `src/games/pickomino-state.ts`; live capture
`docs/recon/pickomino-ops.json`). The last roll and the next `lastop`:

```sh
bga_gamedatas 812345678 | jq '.data.data.op | [.[]] | sort_by(.op_id|tonumber)
  | {lastop: (last.op_id|tonumber), last_roll: (map(select(.op_op=="DADI")) | last.op_args)}'
```

### Downforce (`downforce`, 1195)

Speed cards are named by `type_arg`, not card id (tested live, 2026-12-01):

```sh
# your hand as type_arg → moves
bga_gamedatas 812345678 | jq -c '.data.data as $d | [$d.hand[] | {card: .type_arg, moves: $d.speed_cards[.type_arg]}]'
# the current state and its args (moveCar: color, speed, paths; destination = a path's last space)
bga_gamedatas 812345678 | jq -c '.data.data | {state: .gamestates[.gamestate.id|tostring].name, args: .gamestate.args}'
```

### 6 nimmt! (`sechsnimmt`, 1008)

`table` = the four rows (`{1-4: [card…]}`, ordered by `location_arg`); `hand` = your cards,
`{<card id>: {id, type_arg}}` where `type_arg` is the card's number. Moves send the card
**id**, not its number. A hot seat's hand needs the read made as that seat (`testuser`):

```sh
bga_gamedatas 812345678 | jq -c '.data.data | {rows: (.table | map_values(sort_by(.location_arg|tonumber) | map(.type_arg|tonumber))),
  hand: [.hand[] | {card: (.type_arg|tonumber), id}] | sort_by(.card), professional}'
```

## Rules, tips and how a game sends its actions (any game)

```bash
# The game's catalogue entry: description, ratings, tie-breaker, rulebooks/videos (answers {status, results})
bga_get "/gamelist/gamelist/gameDetails.html?game=heat" \
  | jq '.results | {game_name, tie_breaker_description,
        about: [.metadata[] | select(.type=="description") | .value[].text],
        rulebooks: [.links[] | select(.type=="rules" and .lang=="en") | {label, url, thumb}] | sort_by(-.thumb) | .[:5]}'

# Rules summary and strategy tips: BGA's public wiki (no bridge needed)
curl -s 'https://en.doc.boardgamearena.com/api.php?action=parse&format=json&formatversion=2&redirects=1&prop=wikitext&page=Gamehelpheat' | jq -r .parse.wikitext
curl -s 'https://en.doc.boardgamearena.com/api.php?action=parse&format=json&formatversion=2&redirects=1&prop=wikitext&page=Tips%20heat' | jq -r .parse.wikitext

# The game's client code (public): the version folder is named on the game page (HTML, so plain fpx get)
gs=$(bga_table "$t" | jq -r .data.gameserver)
v=$(fpx get "https://boardgamearena.com/$gs/heat?table=$t" -p bga | grep -oE 'games/heat/[0-9]{6}-[0-9]{4}/' | head -1)
curl -s "https://x.boardgamearena.net/data/themereleases/current/$v/modules/js/Game.js" \
  | grep -oE '.{80}"actPlan".{120}'   # or <game>.js for older games
```

## History

`GET <gameserver>/<game>/<game>/notificationHistory.html?table=<id>&from=0&privateinc=1&history=1`
→ `data.data[]` = `{move_id, time, data: [{type, log, args}]}`. `log` is a template;
substitute its plain `args` and strip HTML:

```sh
bga_history 812345678 | jq -r '.data.data[] | .move_id as $m | (.time | tonumber | todate) as $t
  | .data[] | select(.log != "")
  | "\($m) \($t) \(.log as $l | reduce (.args | to_entries[]? | select(.value | type == "string" or type == "number")) as $a ($l;
      gsub("\\$\\{" + $a.key + "\\}"; ($a.value | tostring))) | gsub("<[^>]*>"; ""))"'
bga_history 812345678 | jq '.data.data | length'          # moves so far
```

Nested-object args (e.g. `${change_preferences}`) stay as placeholders. `time` is
Unix seconds (UTC). `bga_history <id> <from>` starts at a later move.

## Moves

From BGA's framework client (`ly_studio.js`) and each game's bundle
(`https://x.boardgamearena.net/data/themereleases/current/games/<game>/<version>/<game>.js`):

`GET <gameserver>/<game>/<game>/<action>.html?<args>&lock=<uuid v4>&table=<id>&noerrortracking=true`
with the token headers. Booleans are `true` / `false`; an array argument is repeated
as `key[]=…`. `bga_move` builds exactly this, previews it (nothing sent), and with
`--send` sends it once. A hot-seat seat's move adds `testuser=<seat id>` (BGA's hot-seat
view does). **Live-verified 2026-12-01** (a whole Can't Stop hot-seat game): this format,
`actDiceChoice` and `actContinueChoice`; a success answers `{"status":1}`. Every other
action below is from client code only: make its first live use at an unranked /
friendly table and check the game page.

```sh
bga_move 812345678 actContinueChoice continue=false | jq .      # preview: ranked, state, action_listed, request
bga_move --send 812345678 actContinueChoice continue=false      # only after the user confirms
```

| Game | Action | Arguments |
| --- | --- | --- |
| Can't Stop | `actDiceChoice` | `combo_id` (0-2, index into `possibleMoves`), `combo_side` (0 or 1; 0 for a `both` option) |
| Can't Stop | `actContinueChoice` | `continue` (`true` roll again / `false` stop) |
| Can't Stop | `actFailConfirm` | — (acknowledge a bust) |
| Pickomino | `RollDice` | `lastop` |
| Pickomino | `getadie` | `die`, `lastop` |
| Pickomino | `getatile` | `from`, `pid`, `lastop` |
| Downforce | `placeAuction` / `passAuction` | `card` (the card's `type_arg`) / — |
| Downforce | `placeSpeedCard` | `card_id` (the card's `type_arg`) |
| Downforce | `moveCar` | `color`, `destination`, optional `use_best` (`true`/`false`) |
| Downforce | `declineMovement` | — |
| Downforce | `keepPower` | `power` |
| Downforce | `jokerColorchosen` / `betColorchosen` / `colorToRemoveChosen` | `color` |
| Downforce | `movementOrderChosen` | `order` (e.g. `inverse`) |
| 6 nimmt! | `actCardSelect` | `card_id` (the card's id, not its number) |
| 6 nimmt! | `actTakeRow` / `actRowSelect` | `row_id` (1-4) |

Pickomino's `lastop` is the highest `op_id` in `.data.data.op`; `getadie`'s `die` is the
face (6 = worm); `getatile` is `from=<grill tile> pid=0`, or a steal `from=<owner's
position after the player, 1 = next seat> pid=<owner id>`. All three were verified live
(a whole hot-seat game, 2026-12-01); a hot-seat seat's move adds `testuser=<seat id>`.

A move answers the same envelope. A refusal (`status: "0"`, code 6) means nothing was
played. Any other failure after sending — bridge down, timeout, HTTP error — may or
may not have played the move: re-read `bga_gamedatas` before doing anything else.
