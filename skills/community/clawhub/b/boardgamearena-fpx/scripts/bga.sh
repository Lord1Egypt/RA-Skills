# boardgamearena-fpx helper — source me (bash or zsh):
#
#   source <skill>/scripts/bga.sh
#   bga_init                      # once per shell, not in a pipe
#   bga_tables | jq '.data.tables | to_entries[] | .value | {id, game: .game_name, ranked: ((.options["201"] | tostring) != "1" and .unranked == "0")}'
#   bga_gamedatas 812345678 | jq '.data.data.gamestate'
#
# Every call goes through the user's signed-in Board Game Arena tab via `fpx`
# (profile `bga`, override with BGA_PROFILE). BGA's XHR endpoints (`*.html`
# answering JSON) need the session cookies PLUS a per-session request token
# that every signed-in HTML page embeds as `requestToken: '<alnum>'`; it is sent
# as `X-Request-Token` with `X-Requested-With: XMLHttpRequest`. The token (and
# the signed-in user id from the same page) is read once from /gameinprogress
# into BGA_TOKEN / BGA_USER_ID for this shell; a refused token (BGA code 806, or
# an error naming the request token) or an HTML page
# where JSON was expected re-reads it once and retries once (reads only — a
# move is never resent). Run `bga_init` on its own first: a function on the
# left of a pipe runs in a subshell, so a token read there is lost.
#
# Output: the raw JSON envelope `{status: 1, data}` on stdout. A failure
# envelope `{status: "0", error}` is printed too, with the error on stderr.
#
# Return codes: 0 ok · 1 usage · 2 bridge down · 3 bot wall · 4 upstream HTTP
# error (body on stdout) · 5 not signed in to BGA in the paired browser (or
# the token was refused) · 6 BGA refused the request (envelope on stdout).
#
# Needs fpx and jq. Nothing is written to disk.

BGA_ORIGIN='https://boardgamearena.com'

# Read the request token and user id off a signed-in page.
bga_init() {
  local page rc prof
  prof="${BGA_PROFILE:-bga}"
  page="$(fpx get "$BGA_ORIGIN/gameinprogress" -p "$prof")"
  rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "bga: reading $BGA_ORIGIN/gameinprogress failed (fpx exit $rc) — run 'fpx pair -p $prof' (a real round trip that names the missing part)" >&2
    return "$rc"
  fi
  BGA_TOKEN="$(printf '%s' "$page" \
    | grep -oE "requestToken['\"]?[[:space:]]*:[[:space:]]*['\"][A-Za-z0-9]+['\"]" \
    | head -n 1 | sed -E "s/.*['\"]([A-Za-z0-9]+)['\"]\$/\\1/")"
  BGA_USER_ID="$(printf '%s' "$page" \
    | grep -oE "(^|[^A-Za-z0-9_])['\"]?user_id['\"]?[[:space:]]*:[[:space:]]*['\"]?[0-9]+" \
    | head -n 1 | grep -oE '[0-9]+$')"
  if [ -z "$BGA_TOKEN" ]; then
    echo "bga: no request token on $BGA_ORIGIN/gameinprogress — sign in to Board Game Arena in the browser paired with fpx profile '$prof', then retry" >&2
    return 5
  fi
  export BGA_TOKEN BGA_USER_ID
}

# URL-encode one value (jq @uri: space → %20, [ ] → %5B %5D, & → %26).
_bga_uri() {
  printf '%s' "$1" | jq -sRr @uri
}

# _bga_call <path?query relative to the site root> [once]
# `once` = a move: never re-read the token and resend.
_bga_call() {
  local rel="$1" once="${2:-}" out rc attempt st err code bare reason
  bare="/${rel%%\?*}"
  for attempt in 1 2; do
    if [ -z "${BGA_TOKEN:-}" ]; then
      bga_init || return $?
    fi
    out="$(fpx get "$BGA_ORIGIN/$rel" -p "${BGA_PROFILE:-bga}" \
      -H "X-Request-Token: $BGA_TOKEN" -H 'X-Requested-With: XMLHttpRequest')"
    rc=$?
    if [ "$rc" -ne 0 ]; then
      printf '%s\n' "$out"
      return "$rc"
    fi
    st="$(printf '%s' "$out" | jq -r 'if type == "object" then (.status | tostring) else "" end' 2>/dev/null)"
    if [ "$st" = 1 ]; then
      printf '%s\n' "$out"
      return 0
    fi
    if [ -z "$st" ]; then
      reason='answered an HTML page instead of JSON'
    else
      err="$(printf '%s' "$out" | jq -r '(.error // "") | tostring | if . == "" then "no error text" else . end')"
      # A stale token is BGA's code 806 or an error naming the REQUEST token; a game's own refusal
      # can mention tokens ("You do not have enough tokens to do this") and is not one.
      code="$(printf '%s' "$out" | jq -r '(.code // "") | tostring')"
      if [ "$code" = 806 ] || printf '%s' "$err" | grep -qiE 'request.?token'; then
        reason="refused the request token ($err)"
      else
        printf '%s\n' "$out"
        printf 'bga: Board Game Arena refused GET %s: %s\n' "$bare" "$err" >&2
        return 6
      fi
    fi
    BGA_TOKEN=''
    if [ "$attempt" -eq 1 ] && [ -z "$once" ]; then
      continue
    fi
    printf 'bga: GET %s %s — sign in to Board Game Arena in the paired browser, then retry\n' "$bare" "$reason" >&2
    return 5
  done
}

# _bga_id <value> — a numeric table id, or a usage error.
_bga_id() {
  case "${1:-}" in
    '' | *[!0-9]*) return 1 ;;
  esac
  return 0
}

# _bga_resolve <table_id> — sets _BGA_GS, _BGA_GAME, _BGA_RANKED (true/false/empty) from the table record.
# Ranked is game option 201 ("Game mode": 0 Normal, 1 Friendly, 2 Arena; {name, value} here, flat in the
# table list); a Friendly table still says unranked "0", so that field is only the fallback.
_bga_resolve() {
  local rec rc
  rec="$(_bga_call "table/table/tableinfos.html?id=$1")"
  rc=$?
  if [ "$rc" -ne 0 ]; then
    printf '%s\n' "$rec"
    return "$rc"
  fi
  _BGA_GS="$(printf '%s' "$rec" | jq -r '.data.gameserver // "" | tostring')"
  _BGA_GAME="$(printf '%s' "$rec" | jq -r '.data.game_name // "" | tostring')"
  _BGA_RANKED="$(printf '%s' "$rec" | jq -r '
    (.data.options["201"] // null | if type == "object" then .value else . end | if . == null then "" else tostring end) as $mode
    | (.data.unranked // null | if . == null then "" else tostring end) as $u
    | if $mode == "1" then "false" elif $u == "0" then "true" elif $u == "" then "" else "false" end')"
  case "$_BGA_GS" in '' | *[!A-Za-z0-9_-]*) _BGA_GS='' ;; esac
  case "$_BGA_GAME" in '' | *[!A-Za-z0-9_-]*) _BGA_GAME='' ;; esac
  if [ -z "$_BGA_GS" ] || [ -z "$_BGA_GAME" ]; then
    echo "bga: table $1 has no usable gameserver / game_name (not started, or not yours?)" >&2
    return 6
  fi
}

# bga_get <path> [key=value…] — GET any BGA XHR path (relative to the site root).
bga_get() {
  local rel kv q
  rel="${1:-}"
  case "$rel" in
    '' | *://* | //*)
      echo 'usage: bga_get <path relative to https://boardgamearena.com> [key=value…]' >&2
      return 1
      ;;
  esac
  shift
  rel="${rel#/}"
  q=''
  for kv in "$@"; do
    case "$kv" in
      *=*) ;;
      *) echo "bga_get: argument '$kv' is not key=value" >&2; return 1 ;;
    esac
    q="$q&$(_bga_uri "${kv%%=*}")=$(_bga_uri "${kv#*=}")"
  done
  if [ -n "$q" ]; then
    case "$rel" in
      *\?*) rel="$rel$q" ;;
      *) rel="$rel?${q#&}" ;;
    esac
  fi
  _bga_call "$rel"
}

# bga_tables [status] — my tables (default status `play`; omitting it times out server-side).
bga_tables() {
  local st
  st="${1:-play}"
  if [ -z "${BGA_USER_ID:-}" ] || [ -z "${BGA_TOKEN:-}" ]; then
    bga_init || return $?
  fi
  if [ -z "${BGA_USER_ID:-}" ]; then
    echo 'bga: no user id on the signed-in page — sign in to Board Game Arena, then retry' >&2
    return 5
  fi
  _bga_call "tablemanager/tablemanager/tableinfos.html?playersfilter=$BGA_USER_ID&status=$(_bga_uri "$st")"
}

# bga_table <table_id> — one table record.
bga_table() {
  if ! _bga_id "${1:-}"; then echo 'usage: bga_table <numeric table id>' >&2; return 1; fi
  _bga_call "table/table/tableinfos.html?id=$1"
}

# bga_gamedatas <table_id> — the game state (data.data = gamedatas).
bga_gamedatas() {
  if ! _bga_id "${1:-}"; then echo 'usage: bga_gamedatas <numeric table id>' >&2; return 1; fi
  _bga_resolve "$1" || return $?
  _bga_call "$_BGA_GS/$_BGA_GAME/$_BGA_GAME/gamedatas.html?table=$1"
}

# bga_history <table_id> [from] — the game log (data.data[] = moves).
bga_history() {
  local from
  if ! _bga_id "${1:-}"; then echo 'usage: bga_history <numeric table id> [from move]' >&2; return 1; fi
  from="${2:-0}"
  if ! _bga_id "$from"; then echo 'usage: bga_history <numeric table id> [from move]' >&2; return 1; fi
  _bga_resolve "$1" || return $?
  _bga_call "$_BGA_GS/$_BGA_GAME/$_BGA_GAME/notificationHistory.html?table=$1&from=$from&privateinc=1&history=1"
}

_bga_uuid() {
  if command -v uuidgen >/dev/null 2>&1; then
    uuidgen | tr 'A-F' 'a-f'
  elif [ -r /proc/sys/kernel/random/uuid ]; then
    cat /proc/sys/kernel/random/uuid
  else
    echo 'bga: need uuidgen (or /proc/sys/kernel/random/uuid) for the move lock id' >&2
    return 1
  fi
}

# bga_move [--send] <table_id> <action> [key=value…]
# Without --send: a PREVIEW (nothing is sent) — the table's ranked flag, the
# current state, whether that state lists the action, and the request it would
# send. With --send: send the action ONCE (lock = fresh uuid v4); never resent.
bga_move() {
  local send tid action kv q base gd rc lock out
  send=''
  if [ "${1:-}" = '--send' ]; then send=1; shift; fi
  tid="${1:-}"
  action="${2:-}"
  if ! _bga_id "$tid"; then
    echo 'usage: bga_move [--send] <numeric table id> <action> [key=value…]' >&2
    return 1
  fi
  case "$action" in
    '' | *[!A-Za-z0-9_]*)
      echo 'usage: bga_move [--send] <numeric table id> <action> [key=value…]  (action: letters, digits, _)' >&2
      return 1
      ;;
  esac
  shift 2
  q=''
  for kv in "$@"; do
    case "$kv" in
      *=*) ;;
      *) echo "bga_move: argument '$kv' is not key=value" >&2; return 1 ;;
    esac
    q="$q$(_bga_uri "${kv%%=*}")=$(_bga_uri "${kv#*=}")&"
  done
  _bga_resolve "$tid" || return $?
  base="$_BGA_GS/$_BGA_GAME/$_BGA_GAME"
  if [ -z "$send" ]; then
    gd="$(_bga_call "$base/gamedatas.html?table=$tid")"
    rc=$?
    if [ "$rc" -ne 0 ]; then
      printf '%s\n' "$gd"
      return "$rc"
    fi
    printf '%s' "$gd" | jq \
      --arg tid "$tid" --arg game "$_BGA_GAME" --arg ranked "$_BGA_RANKED" --arg action "$action" \
      --arg request "/$base/$action.html?${q}table=$tid&noerrortracking=true" \
      --arg page "$BGA_ORIGIN/$_BGA_GS/$_BGA_GAME?table=$tid" '
      (.data.data // {}) as $d
      | ($d.gamestate.id // "" | tostring) as $sid
      | (($d.gamestates // {})[$sid] // {}) as $st
      | {
          sent: false,
          table_id: $tid,
          game: $game,
          ranked: (if $ranked == "" then null else ($ranked == "true") end),
          state: ($st.name // $d.gamestate.name // null),
          active_player: ($d.gamestate.active_player // null),
          action: $action,
          action_listed: ((($st.possibleactions // []) | index($action)) != null),
          request: $request,
          page: $page
        }'
    if [ "$_BGA_RANKED" = true ]; then
      echo "bga: table $tid is RANKED — outside assistance in ranked Board Game Arena play breaks BGA's rules; use friendly / unranked tables" >&2
    fi
    echo 'bga: preview only, nothing sent — after the user confirms, re-run with --send' >&2
    return 0
  fi
  lock="$(_bga_uuid)" || return 1
  out="$(_bga_call "$base/$action.html?${q}lock=$lock&table=$tid&noerrortracking=true" once)"
  rc=$?
  printf '%s\n' "$out"
  if [ "$rc" -ne 0 ] && [ "$rc" -ne 6 ]; then
    echo "bga: the move may or may not have been played — re-read the table (bga_gamedatas $tid) before trying again; never resend blindly" >&2
  fi
  return "$rc"
}
