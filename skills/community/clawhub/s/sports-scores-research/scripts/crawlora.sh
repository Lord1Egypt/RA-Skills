#!/usr/bin/env bash
# Crawlora REST helper — minimal, dependency-free (curl only).
# Calls https://api.crawlora.net/api/v1 with your Crawlora API key.
# Get a free key (2,000 credits/mo, no card) at https://crawlora.net?utm_source=github&utm_medium=referral&utm_campaign=crawlora-skills.
#
# Usage:
#   GET  :  crawlora.sh /path
#
# GET key=value args become the query string. Prints raw JSON to stdout — pipe into `jq`.
set -euo pipefail

: "${CRAWLORA_API_KEY:?Set CRAWLORA_API_KEY first — get a free key at https://crawlora.net?utm_source=github&utm_medium=referral&utm_campaign=crawlora-skills}"
# The key is written to a curl config file below. Restrict it to the key
# alphabet so a newline, quote, or config directive cannot alter that file.
case "$CRAWLORA_API_KEY" in
  *[!A-Za-z0-9._-]*) echo "invalid CRAWLORA_API_KEY format" >&2; exit 2 ;;
esac
# Fixed, non-overridable: an env-configurable base URL would let anything that
# can set CRAWLORA_API_BASE redirect this key to an attacker-controlled host.
base="https://api.crawlora.net/api/v1"

method="GET"
args=()
while [ $# -gt 0 ]; do
  case "$1" in
    -X|-d) echo "only GET are supported by the sports-scores-research skill" >&2; exit 2 ;;
    *) args+=("$1"); shift ;;
  esac
done

[ "${#args[@]}" -ge 1 ] || { echo "usage: crawlora.sh /<route> [k=v ...]" >&2; exit 2; }
path="${args[0]}"
rest=("${args[@]:1}")

# This skill's helper is limited to its documented Crawlora route set. Keep
# caller-account surfaces and unrelated API routes out of the helper even if
# someone supplies an undocumented path directly.
case "$method" in
  GET) ;;
  *)
    echo "only GET are supported by the sports-scores-research skill" >&2
    exit 2
    ;;
esac

# Reject path syntax that could smuggle a route through a shell glob check.
case "$path" in
  ""|*[?#%]*|*..*|*//* )
    echo "invalid path for the sports-scores-research skill" >&2
    exit 2
    ;;
esac

# Static routes use escaped case patterns. Parameterized routes use anchored
# extended regular expressions so every {param} is exactly one non-empty path
# segment; unlike a case '*', [^/]+ cannot consume another slash.
route_allowed=false
case "$path" in
  /cricinfo/ball-by-ball) route_allowed=true ;;
  /cricinfo/calendar) route_allowed=true ;;
  /cricinfo/commentary) route_allowed=true ;;
  /cricinfo/grounds) route_allowed=true ;;
  /cricinfo/live) route_allowed=true ;;
  /cricinfo/match) route_allowed=true ;;
  /cricinfo/match-impact-player) route_allowed=true ;;
  /cricinfo/match-statistics) route_allowed=true ;;
  /cricinfo/news) route_allowed=true ;;
  /cricinfo/photos) route_allowed=true ;;
  /cricinfo/rankings) route_allowed=true ;;
  /cricinfo/records) route_allowed=true ;;
  /cricinfo/records/index) route_allowed=true ;;
  /cricinfo/rss) route_allowed=true ;;
  /cricinfo/scores) route_allowed=true ;;
  /cricinfo/series) route_allowed=true ;;
  /cricinfo/squads) route_allowed=true ;;
  /cricinfo/stats) route_allowed=true ;;
  /cricinfo/story) route_allowed=true ;;
  /cricinfo/team) route_allowed=true ;;
  /cricinfo/team/schedule) route_allowed=true ;;
  /cricinfo/teams) route_allowed=true ;;
  /cricinfo/venue) route_allowed=true ;;
  /cricinfo/venue/matches) route_allowed=true ;;
  /cricinfo/videos) route_allowed=true ;;
  /draftkings/sportsbook/event) route_allowed=true ;;
  /draftkings/sportsbook/event-context) route_allowed=true ;;
  /draftkings/sportsbook/event-markets) route_allowed=true ;;
  /draftkings/sportsbook/featured-leagues) route_allowed=true ;;
  /draftkings/sportsbook/futures) route_allowed=true ;;
  /draftkings/sportsbook/league-events) route_allowed=true ;;
  /draftkings/sportsbook/leagues) route_allowed=true ;;
  /draftkings/sportsbook/live) route_allowed=true ;;
  /draftkings/sportsbook/odds) route_allowed=true ;;
  /draftkings/sportsbook/quick-links) route_allowed=true ;;
  /draftkings/sportsbook/team) route_allowed=true ;;
  /draftkings/sportsbook/teams) route_allowed=true ;;
  /espn/athlete) route_allowed=true ;;
  /espn/athlete-gamelog) route_allowed=true ;;
  /espn/athlete-splits) route_allowed=true ;;
  /espn/game-summary) route_allowed=true ;;
  /espn/news) route_allowed=true ;;
  /espn/rankings) route_allowed=true ;;
  /espn/scoreboard) route_allowed=true ;;
  /espn/standings) route_allowed=true ;;
  /espn/team) route_allowed=true ;;
  /espn/team-roster) route_allowed=true ;;
  /espn/team-schedule) route_allowed=true ;;
  /espn/team-stats) route_allowed=true ;;
  /espn/teams) route_allowed=true ;;
  /espn/transactions) route_allowed=true ;;
  /mlb/discovery) route_allowed=true ;;
  /mlb/editorial-feed) route_allowed=true ;;
  /mlb/game) route_allowed=true ;;
  /mlb/game-boxscore) route_allowed=true ;;
  /mlb/game-play-by-play) route_allowed=true ;;
  /mlb/league-leaders) route_allowed=true ;;
  /mlb/league-stats) route_allowed=true ;;
  /mlb/player) route_allowed=true ;;
  /mlb/player-stats) route_allowed=true ;;
  /mlb/prospect-rankings) route_allowed=true ;;
  /mlb/prospect-stats) route_allowed=true ;;
  /mlb/schedule) route_allowed=true ;;
  /mlb/search) route_allowed=true ;;
  /mlb/standings) route_allowed=true ;;
  /mlb/statcast-abs-challenges) route_allowed=true ;;
  /mlb/statcast-active-spin) route_allowed=true ;;
  /mlb/statcast-arm-angle) route_allowed=true ;;
  /mlb/statcast-arm-strength) route_allowed=true ;;
  /mlb/statcast-arm-strength-player) route_allowed=true ;;
  /mlb/statcast-arm-value) route_allowed=true ;;
  /mlb/statcast-arm-value-details) route_allowed=true ;;
  /mlb/statcast-baserunning) route_allowed=true ;;
  /mlb/statcast-bat-tracking) route_allowed=true ;;
  /mlb/statcast-batted-ball) route_allowed=true ;;
  /mlb/statcast-birthday-index) route_allowed=true ;;
  /mlb/statcast-catcher-blocking) route_allowed=true ;;
  /mlb/statcast-catcher-blocking-details) route_allowed=true ;;
  /mlb/statcast-catcher-framing) route_allowed=true ;;
  /mlb/statcast-catcher-framing-details) route_allowed=true ;;
  /mlb/statcast-catcher-pop-time) route_allowed=true ;;
  /mlb/statcast-catcher-stance) route_allowed=true ;;
  /mlb/statcast-catcher-throwing) route_allowed=true ;;
  /mlb/statcast-catcher-throwing-details) route_allowed=true ;;
  /mlb/statcast-expected) route_allowed=true ;;
  /mlb/statcast-fielding-run-value) route_allowed=true ;;
  /mlb/statcast-first-base-receiving) route_allowed=true ;;
  /mlb/statcast-first-base-receiving-details) route_allowed=true ;;
  /mlb/statcast-home-runs) route_allowed=true ;;
  /mlb/statcast-home-runs-details) route_allowed=true ;;
  /mlb/statcast-leaders) route_allowed=true ;;
  /mlb/statcast-oaa) route_allowed=true ;;
  /mlb/statcast-park-factors) route_allowed=true ;;
  /mlb/statcast-percentile) route_allowed=true ;;
  /mlb/statcast-pitch-arsenal) route_allowed=true ;;
  /mlb/statcast-pitch-arsenal-details) route_allowed=true ;;
  /mlb/statcast-pitch-arsenals) route_allowed=true ;;
  /mlb/statcast-pitch-movement) route_allowed=true ;;
  /mlb/statcast-pitch-tempo) route_allowed=true ;;
  /mlb/statcast-pitch-tempo-player) route_allowed=true ;;
  /mlb/statcast-pitch-timer) route_allowed=true ;;
  /mlb/statcast-player-details) route_allowed=true ;;
  /mlb/statcast-rolling) route_allowed=true ;;
  /mlb/statcast-run-value) route_allowed=true ;;
  /mlb/statcast-running-game) route_allowed=true ;;
  /mlb/statcast-running-game-details) route_allowed=true ;;
  /mlb/statcast-sprint-speed) route_allowed=true ;;
  /mlb/statcast-sprint-speed-teams) route_allowed=true ;;
  /mlb/statcast-swing-path) route_allowed=true ;;
  /mlb/statcast-swing-timing) route_allowed=true ;;
  /mlb/statcast-swing-timing-details) route_allowed=true ;;
  /mlb/statcast-top-performers) route_allowed=true ;;
  /mlb/statcast-year-to-year) route_allowed=true ;;
  /mlb/team-roster) route_allowed=true ;;
  /mlb/team-stats) route_allowed=true ;;
  /mlb/teams) route_allowed=true ;;
  /mlb/transactions) route_allowed=true ;;
  /sofascore/categories) route_allowed=true ;;
  /sofascore/category-tournaments) route_allowed=true ;;
  /sofascore/daily-categories) route_allowed=true ;;
  /sofascore/default-tournaments) route_allowed=true ;;
  /sofascore/draft) route_allowed=true ;;
  /sofascore/draft-picks) route_allowed=true ;;
  /sofascore/esports-game) route_allowed=true ;;
  /sofascore/event) route_allowed=true ;;
  /sofascore/event-at-bat-pitches) route_allowed=true ;;
  /sofascore/event-at-bats) route_allowed=true ;;
  /sofascore/event-average-positions) route_allowed=true ;;
  /sofascore/event-baseball-top-performers) route_allowed=true ;;
  /sofascore/event-best-players) route_allowed=true ;;
  /sofascore/event-comments) route_allowed=true ;;
  /sofascore/event-esports-games) route_allowed=true ;;
  /sofascore/event-graph) route_allowed=true ;;
  /sofascore/event-h2h) route_allowed=true ;;
  /sofascore/event-highlights) route_allowed=true ;;
  /sofascore/event-incidents) route_allowed=true ;;
  /sofascore/event-innings) route_allowed=true ;;
  /sofascore/event-lineups) route_allowed=true ;;
  /sofascore/event-managers) route_allowed=true ;;
  /sofascore/event-odds) route_allowed=true ;;
  /sofascore/event-player-actions) route_allowed=true ;;
  /sofascore/event-player-heatmap) route_allowed=true ;;
  /sofascore/event-player-statistics) route_allowed=true ;;
  /sofascore/event-point-by-point) route_allowed=true ;;
  /sofascore/event-pregame-form) route_allowed=true ;;
  /sofascore/event-shotmap) route_allowed=true ;;
  /sofascore/event-statistics) route_allowed=true ;;
  /sofascore/event-team-heatmap) route_allowed=true ;;
  /sofascore/event-team-shotmap) route_allowed=true ;;
  /sofascore/event-team-streaks) route_allowed=true ;;
  /sofascore/event-tennis-power) route_allowed=true ;;
  /sofascore/event-tv-channels) route_allowed=true ;;
  /sofascore/event-votes) route_allowed=true ;;
  /sofascore/live-events) route_allowed=true ;;
  /sofascore/manager) route_allowed=true ;;
  /sofascore/manager-events) route_allowed=true ;;
  /sofascore/media) route_allowed=true ;;
  /sofascore/mma-card) route_allowed=true ;;
  /sofascore/mma-schedule) route_allowed=true ;;
  /sofascore/newly-added-events) route_allowed=true ;;
  /sofascore/news-posts) route_allowed=true ;;
  /sofascore/odds-dropping) route_allowed=true ;;
  /sofascore/odds-winning) route_allowed=true ;;
  /sofascore/player) route_allowed=true ;;
  /sofascore/player-attributes) route_allowed=true ;;
  /sofascore/player-events) route_allowed=true ;;
  /sofascore/player-last-year-summary) route_allowed=true ;;
  /sofascore/player-national-team-statistics) route_allowed=true ;;
  /sofascore/player-penalty-history) route_allowed=true ;;
  /sofascore/player-ratings) route_allowed=true ;;
  /sofascore/player-season-heatmap) route_allowed=true ;;
  /sofascore/player-season-statistics) route_allowed=true ;;
  /sofascore/player-statistical-rankings) route_allowed=true ;;
  /sofascore/player-statistics) route_allowed=true ;;
  /sofascore/player-statistics-seasons) route_allowed=true ;;
  /sofascore/player-tournament-events) route_allowed=true ;;
  /sofascore/player-tournaments) route_allowed=true ;;
  /sofascore/player-transfers) route_allowed=true ;;
  /sofascore/ranking-types) route_allowed=true ;;
  /sofascore/rankings) route_allowed=true ;;
  /sofascore/referee) route_allowed=true ;;
  /sofascore/referee-events) route_allowed=true ;;
  /sofascore/referee-statistics) route_allowed=true ;;
  /sofascore/round-events) route_allowed=true ;;
  /sofascore/scheduled-events) route_allowed=true ;;
  /sofascore/scheduled-tournaments) route_allowed=true ;;
  /sofascore/search) route_allowed=true ;;
  /sofascore/search-typed) route_allowed=true ;;
  /sofascore/season-events) route_allowed=true ;;
  /sofascore/sports) route_allowed=true ;;
  /sofascore/stage) route_allowed=true ;;
  /sofascore/stage-categories) route_allowed=true ;;
  /sofascore/stage-driver-performance) route_allowed=true ;;
  /sofascore/stage-featured) route_allowed=true ;;
  /sofascore/stage-schedule) route_allowed=true ;;
  /sofascore/stage-seasons) route_allowed=true ;;
  /sofascore/stage-standings) route_allowed=true ;;
  /sofascore/stage-substages) route_allowed=true ;;
  /sofascore/standings) route_allowed=true ;;
  /sofascore/team) route_allowed=true ;;
  /sofascore/team-achievements) route_allowed=true ;;
  /sofascore/team-events) route_allowed=true ;;
  /sofascore/team-goal-distributions) route_allowed=true ;;
  /sofascore/team-near-events) route_allowed=true ;;
  /sofascore/team-of-the-week) route_allowed=true ;;
  /sofascore/team-of-the-week-periods) route_allowed=true ;;
  /sofascore/team-performance) route_allowed=true ;;
  /sofascore/team-player-statistics) route_allowed=true ;;
  /sofascore/team-player-statistics-seasons) route_allowed=true ;;
  /sofascore/team-players) route_allowed=true ;;
  /sofascore/team-rankings) route_allowed=true ;;
  /sofascore/team-season-statistics) route_allowed=true ;;
  /sofascore/team-stage-races) route_allowed=true ;;
  /sofascore/team-stage-seasons) route_allowed=true ;;
  /sofascore/team-statistics-seasons) route_allowed=true ;;
  /sofascore/team-top-players) route_allowed=true ;;
  /sofascore/team-tournaments) route_allowed=true ;;
  /sofascore/team-transfers) route_allowed=true ;;
  /sofascore/tennis-player-grand-slam-results) route_allowed=true ;;
  /sofascore/tournament-cuptree) route_allowed=true ;;
  /sofascore/tournament-featured-events) route_allowed=true ;;
  /sofascore/tournament-info) route_allowed=true ;;
  /sofascore/tournament-player-of-the-season) route_allowed=true ;;
  /sofascore/tournament-player-statistics) route_allowed=true ;;
  /sofascore/tournament-rounds) route_allowed=true ;;
  /sofascore/tournament-seasons) route_allowed=true ;;
  /sofascore/tournament-statistics-info) route_allowed=true ;;
  /sofascore/tournament-team-of-the-season) route_allowed=true ;;
  /sofascore/tournament-teams) route_allowed=true ;;
  /sofascore/tournament-top-players) route_allowed=true ;;
  /sofascore/tournament-top-teams) route_allowed=true ;;
  /sofascore/tournament-venues) route_allowed=true ;;
  /sofascore/tournament-winners) route_allowed=true ;;
  /sofascore/tournaments-with-feature) route_allowed=true ;;
  /sofascore/transfer-feed) route_allowed=true ;;
  /sofascore/trending-events) route_allowed=true ;;
  /sofascore/trending-players) route_allowed=true ;;
  /sofascore/venue) route_allowed=true ;;
  /sofascore/venue-events) route_allowed=true ;;
  /sportskeeda/article) route_allowed=true ;;
  /sportskeeda/author) route_allowed=true ;;
  /sportskeeda/college-basketball-schedule) route_allowed=true ;;
  /sportskeeda/college-basketball-schedule-options) route_allowed=true ;;
  /sportskeeda/cricket-commentary) route_allowed=true ;;
  /sportskeeda/cricket-match) route_allowed=true ;;
  /sportskeeda/depth-chart) route_allowed=true ;;
  /sportskeeda/draft-picks) route_allowed=true ;;
  /sportskeeda/draft-picks-options) route_allowed=true ;;
  /sportskeeda/event-calendar) route_allowed=true ;;
  /sportskeeda/event-calendar-options) route_allowed=true ;;
  /sportskeeda/feed) route_allowed=true ;;
  /sportskeeda/football-data) route_allowed=true ;;
  /sportskeeda/football-options) route_allowed=true ;;
  /sportskeeda/guessing-game) route_allowed=true ;;
  /sportskeeda/guessing-game-entities) route_allowed=true ;;
  /sportskeeda/guessing-games) route_allowed=true ;;
  /sportskeeda/nba-queries) route_allowed=true ;;
  /sportskeeda/news) route_allowed=true ;;
  /sportskeeda/page-data) route_allowed=true ;;
  /sportskeeda/page-options) route_allowed=true ;;
  /sportskeeda/player-stats) route_allowed=true ;;
  /sportskeeda/profile) route_allowed=true ;;
  /sportskeeda/quiz) route_allowed=true ;;
  /sportskeeda/quiz-categories) route_allowed=true ;;
  /sportskeeda/quizzes) route_allowed=true ;;
  /sportskeeda/salary-cap) route_allowed=true ;;
  /sportskeeda/schedule) route_allowed=true ;;
  /sportskeeda/sections) route_allowed=true ;;
  /sportskeeda/sitemap-items) route_allowed=true ;;
  /sportskeeda/sitemaps) route_allowed=true ;;
  /sportskeeda/standings) route_allowed=true ;;
  /sportskeeda/standings-options) route_allowed=true ;;
  /sportskeeda/taxonomy-search) route_allowed=true ;;
  /sportskeeda/topic) route_allowed=true ;;
  /sportskeeda/trade-values) route_allowed=true ;;
  /sportskeeda/transactions) route_allowed=true ;;
  /sportskeeda/transactions-options) route_allowed=true ;;
  /sportskeeda/video) route_allowed=true ;;
  /sportskeeda/videos) route_allowed=true ;;
  /sportskeeda/wiki-activity) route_allowed=true ;;
  /sportskeeda/wiki-article) route_allowed=true ;;
  /sportskeeda/wiki-categories) route_allowed=true ;;
  /sportskeeda/wiki-contributors) route_allowed=true ;;
  /sportskeeda/wiki-issues) route_allowed=true ;;
  /sportskeeda/wiki-options) route_allowed=true ;;
  /sportskeeda/wiki-pages) route_allowed=true ;;
  /sportskeeda/wiki-summary) route_allowed=true ;;
  /strava/challenges) route_allowed=true ;;
  /strava/routes) route_allowed=true ;;
  /strava/routes/detail) route_allowed=true ;;
esac
if [ "$route_allowed" = false ]; then
  route_regexes=(
  '^/strava/clubs/[^/]+$'
  )
  for route_regex in ${route_regexes[@]+"${route_regexes[@]}"}; do
    if [[ "$path" =~ $route_regex ]]; then
      route_allowed=true
      break
    fi
  done
fi
if [ "$route_allowed" = false ]; then
  echo "path is not in the sports-scores-research skill catalog" >&2
  exit 2
fi



# Keep the API key out of the curl process command line. A private temporary
# config supplies the header and is removed automatically on exit.
umask 077
curl_config="$(mktemp "${TMPDIR:-/tmp}/crawlora-curl.XXXXXX")"
chmod 600 "$curl_config"
trap 'rm -f "$curl_config"' EXIT
printf 'header = "x-api-key: %s"\n' "$CRAWLORA_API_KEY" >"$curl_config"
auth=(--config "$curl_config")

# GET-only skill: no request body or alternate method is accepted.
# -G + --data-urlencode URL-encodes each value (so spaces etc. are safe).
qs=()
for kv in ${rest[@]+"${rest[@]}"}; do
  [ -n "$kv" ] || continue
  case "$kv" in
    *@*) echo "@ is not allowed in query arguments" >&2; exit 2 ;;
  esac
  qs+=(--data-urlencode "$kv")
done
curl -q -fsS -G "${auth[@]}" ${qs[@]+"${qs[@]}"} "${base}${path}"