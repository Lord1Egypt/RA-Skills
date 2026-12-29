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
    -X|-d) echo "only GET are supported by the gaming-research skill" >&2; exit 2 ;;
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
    echo "only GET are supported by the gaming-research skill" >&2
    exit 2
    ;;
esac

# Reject path syntax that could smuggle a route through a shell glob check.
case "$path" in
  ""|*[?#%]*|*..*|*//* )
    echo "invalid path for the gaming-research skill" >&2
    exit 2
    ;;
esac

# Static routes use escaped case patterns. Parameterized routes use anchored
# extended regular expressions so every {param} is exactly one non-empty path
# segment; unlike a case '*', [^/]+ cannot consume another slash.
route_allowed=false
case "$path" in
  /playstation/browse) route_allowed=true ;;
  /playstation/category) route_allowed=true ;;
  /playstation/concept) route_allowed=true ;;
  /playstation/concept/reviews) route_allowed=true ;;
  /playstation/deals) route_allowed=true ;;
  /playstation/latest) route_allowed=true ;;
  /playstation/page) route_allowed=true ;;
  /playstation/product) route_allowed=true ;;
  /playstation/search) route_allowed=true ;;
  /playstation/suggest) route_allowed=true ;;
  /roblox/badges) route_allowed=true ;;
  /roblox/game) route_allowed=true ;;
  /roblox/rankings) route_allowed=true ;;
  /roblox/search) route_allowed=true ;;
  /steam/achievements) route_allowed=true ;;
  /steam/app) route_allowed=true ;;
  /steam/app/depots) route_allowed=true ;;
  /steam/app/dlc) route_allowed=true ;;
  /steam/app/events) route_allowed=true ;;
  /steam/app/followers) route_allowed=true ;;
  /steam/app/info) route_allowed=true ;;
  /steam/app/updates) route_allowed=true ;;
  /steam/bundle) route_allowed=true ;;
  /steam/catalog) route_allowed=true ;;
  /steam/categories) route_allowed=true ;;
  /steam/changes) route_allowed=true ;;
  /steam/charts/best-of-year) route_allowed=true ;;
  /steam/charts/concurrent) route_allowed=true ;;
  /steam/charts/monthly-top-releases) route_allowed=true ;;
  /steam/charts/most-played) route_allowed=true ;;
  /steam/charts/steam-deck) route_allowed=true ;;
  /steam/charts/top-releases) route_allowed=true ;;
  /steam/charts/yearly-top-releases) route_allowed=true ;;
  /steam/community-recommendations) route_allowed=true ;;
  /steam/curator) route_allowed=true ;;
  /steam/curator/lists) route_allowed=true ;;
  /steam/curator/reviews) route_allowed=true ;;
  /steam/curators) route_allowed=true ;;
  /steam/discussions/boards) route_allowed=true ;;
  /steam/discussions/search) route_allowed=true ;;
  /steam/featured) route_allowed=true ;;
  /steam/featured-categories) route_allowed=true ;;
  /steam/guides) route_allowed=true ;;
  /steam/guides/discovery) route_allowed=true ;;
  /steam/guides/featured) route_allowed=true ;;
  /steam/hardware-survey) route_allowed=true ;;
  /steam/items) route_allowed=true ;;
  /steam/market/listing) route_allowed=true ;;
  /steam/market/price) route_allowed=true ;;
  /steam/market/search) route_allowed=true ;;
  /steam/news) route_allowed=true ;;
  /steam/package) route_allowed=true ;;
  /steam/package/contents) route_allowed=true ;;
  /steam/players) route_allowed=true ;;
  /steam/points-shop/apps) route_allowed=true ;;
  /steam/points-shop/items) route_allowed=true ;;
  /steam/promotions) route_allowed=true ;;
  /steam/reviews) route_allowed=true ;;
  /steam/reviews/histogram) route_allowed=true ;;
  /steam/search) route_allowed=true ;;
  /steam/search/filters) route_allowed=true ;;
  /steam/search/results) route_allowed=true ;;
  /steam/stats/bandwidth) route_allowed=true ;;
  /steam/stats/downloads) route_allowed=true ;;
  /steam/stats/downloads/networks) route_allowed=true ;;
  /steam/stats/users) route_allowed=true ;;
  /steam/steamspy) route_allowed=true ;;
  /steam/tags) route_allowed=true ;;
  /steam/tags/list) route_allowed=true ;;
  /steam/top-sellers) route_allowed=true ;;
  /steam/top-sellers/countries) route_allowed=true ;;
  /steam/workshop) route_allowed=true ;;
  /steam/workshop/discovery) route_allowed=true ;;
esac
if [ "$route_allowed" = false ]; then
  route_regexes=(
  '^/steam/apps/[^/]+/media$'
  '^/steam/apps/[^/]+/media/discovery$'
  '^/steam/category/[^/]+$'
  '^/steam/creators/[^/]+$'
  '^/steam/creators/[^/]+/media$'
  '^/steam/creators/[^/]+/media/discovery$'
  '^/steam/creators/[^/]+/workshop$'
  '^/steam/creators/[^/]+/workshop/discovery$'
  '^/steam/discussions/boards/[^/]+/topics$'
  '^/steam/discussions/threads/[^/]+$'
  '^/steam/guides/[^/]+$'
  '^/steam/guides/[^/]+/comments$'
  '^/steam/guides/authors/[^/]+$'
  '^/steam/guides/authors/[^/]+/discovery$'
  '^/steam/workshop/items/[^/]+$'
  '^/steam/workshop/items/[^/]+/comments$'
  )
  for route_regex in ${route_regexes[@]+"${route_regexes[@]}"}; do
    if [[ "$path" =~ $route_regex ]]; then
      route_allowed=true
      break
    fi
  done
fi
if [ "$route_allowed" = false ]; then
  echo "path is not in the gaming-research skill catalog" >&2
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