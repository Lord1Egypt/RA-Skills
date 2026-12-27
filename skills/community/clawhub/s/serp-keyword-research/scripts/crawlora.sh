#!/usr/bin/env bash
# Crawlora REST helper — minimal, dependency-free (curl only).
# Calls https://api.crawlora.net/api/v1 with your Crawlora API key.
# Get a free key (2,000 credits/mo, no card) at https://crawlora.net?utm_source=github&utm_medium=referral&utm_campaign=crawlora-skills.
#
# Usage:
#   GET  :  crawlora.sh /amazon/search k=laptop s=relevanceblender
#   GET  :  crawlora.sh /youtube/transcript/dQw4w9WgXcQ
#   POST :  crawlora.sh -X POST /google/search '{"keyword":"web scraping api","language":"en","country":"us"}'
#   POST :  crawlora.sh -X POST /google/trends/explore/interest-over-time '{"keywords":["bitcoin"]}'
#
# GET key=value args become the query string. POST takes one JSON body argument
# (or pass it with -d '<json>'). Prints raw JSON to stdout — pipe into `jq`.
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
body=""
args=()
while [ $# -gt 0 ]; do
  case "$1" in
    -X)
      [ $# -ge 2 ] || { echo "-X requires an HTTP method" >&2; exit 2; }
      method="$2"; shift 2 ;;
    -d)
      [ $# -ge 2 ] || { echo "-d requires a request body" >&2; exit 2; }
      body="$2"; shift 2 ;;
    *)  args+=("$1"); shift ;;
  esac
done

[ "${#args[@]}" -ge 1 ] || { echo "usage: crawlora.sh [-X METHOD] /path [k=v ... | json-body]" >&2; exit 2; }
path="${args[0]}"
rest=("${args[@]:1}")

# This skill's helper is limited to its documented Crawlora route set. Keep
# caller-account surfaces and unrelated API routes out of the helper even if
# someone supplies an undocumented path directly.
case "$method" in
  GET|POST) ;;
  *)
    echo "only GET and POST are supported by the serp-keyword-research skill" >&2
    exit 2
    ;;
esac

# Reject path syntax that could smuggle a route through a shell glob check.
case "$path" in
  ""|*[?#%]*|*..*|*//* )
    echo "invalid path for the serp-keyword-research skill" >&2
    exit 2
    ;;
esac

# Static routes use escaped case patterns. Parameterized routes use anchored
# extended regular expressions so every {param} is exactly one non-empty path
# segment; unlike a case '*', [^/]+ cannot consume another slash.
route_allowed=false
case "$path" in
  /baidu/search) route_allowed=true ;;
  /baidu/suggest) route_allowed=true ;;
  /bing/images) route_allowed=true ;;
  /bing/news) route_allowed=true ;;
  /bing/search) route_allowed=true ;;
  /bing/suggest) route_allowed=true ;;
  /bing/videos) route_allowed=true ;;
  /brave/images) route_allowed=true ;;
  /brave/news) route_allowed=true ;;
  /brave/search) route_allowed=true ;;
  /brave/suggest) route_allowed=true ;;
  /brave/videos) route_allowed=true ;;
  /duckduckgo/image) route_allowed=true ;;
  /duckduckgo/news) route_allowed=true ;;
  /duckduckgo/search) route_allowed=true ;;
  /duckduckgo/shopping) route_allowed=true ;;
  /duckduckgo/suggest) route_allowed=true ;;
  /duckduckgo/video) route_allowed=true ;;
  /google/ads-transparency/ads) route_allowed=true ;;
  /google/ads-transparency/advertisers/search) route_allowed=true ;;
  /google/ads-transparency/enums) route_allowed=true ;;
  /google/arts/search) route_allowed=true ;;
  /google/books/search) route_allowed=true ;;
  /google/discussions) route_allowed=true ;;
  /google/flights/search) route_allowed=true ;;
  /google/hotels) route_allowed=true ;;
  /google/image) route_allowed=true ;;
  /google/images/about) route_allowed=true ;;
  /google/lens/ai-mode) route_allowed=true ;;
  /google/lens/exact) route_allowed=true ;;
  /google/lens/languages) route_allowed=true ;;
  /google/lens/ocr) route_allowed=true ;;
  /google/lens/translate) route_allowed=true ;;
  /google/lens/visual) route_allowed=true ;;
  /google/news) route_allowed=true ;;
  /google/news/topics) route_allowed=true ;;
  /google/ngrams) route_allowed=true ;;
  /google/ngrams/corpora) route_allowed=true ;;
  /google/scholar/search) route_allowed=true ;;
  /google/search) route_allowed=true ;;
  /google/shopping) route_allowed=true ;;
  /google/shopping/product) route_allowed=true ;;
  /google/suggest) route_allowed=true ;;
  /google/translate) route_allowed=true ;;
  /google/translate/batch) route_allowed=true ;;
  /google/translate/languages) route_allowed=true ;;
  /google/translate/tts) route_allowed=true ;;
  /google/trends/categories) route_allowed=true ;;
  /google/trends/enums) route_allowed=true ;;
  /google/trends/explore) route_allowed=true ;;
  /google/trends/explore/interest-by-region) route_allowed=true ;;
  /google/trends/explore/interest-over-time) route_allowed=true ;;
  /google/trends/explore/related-topics) route_allowed=true ;;
  /google/trends/explore/rising-queries) route_allowed=true ;;
  /google/trends/explore/top-queries) route_allowed=true ;;
  /google/trends/locations) route_allowed=true ;;
  /google/trends/trending) route_allowed=true ;;
  /google/trends/trending/detail) route_allowed=true ;;
  /google/videos) route_allowed=true ;;
  /qwant/suggest) route_allowed=true ;;
  /startpage/suggest) route_allowed=true ;;
  /yahoo-search/images) route_allowed=true ;;
  /yahoo-search/local) route_allowed=true ;;
  /yahoo-search/news) route_allowed=true ;;
  /yahoo-search/search) route_allowed=true ;;
  /yahoo-search/suggest) route_allowed=true ;;
  /yahoo-search/videos) route_allowed=true ;;
  /yandex/search) route_allowed=true ;;
  /yandex/suggest) route_allowed=true ;;
esac
if [ "$route_allowed" = false ]; then
  route_regexes=(
  '^/google/ads-transparency/ad/[^/]+/[^/]+$'
  '^/google/ads-transparency/advertisers/[^/]+$'
  '^/google/arts/asset/[^/]+$'
  '^/google/arts/story/[^/]+$'
  '^/google/books/volume/[^/]+$'
  '^/google/hotels/entity/[^/]+$'
  '^/google/hotels/entity/[^/]+/reviews$'
  '^/google/news/topic/[^/]+$'
  '^/google/scholar/author/[^/]+$'
  )
  for route_regex in ${route_regexes[@]+"${route_regexes[@]}"}; do
    if [[ "$path" =~ $route_regex ]]; then
      route_allowed=true
      break
    fi
  done
fi
if [ "$route_allowed" = false ]; then
  echo "path is not in the serp-keyword-research skill catalog" >&2
  exit 2
fi

# Enforce the documented HTTP method for each route, not just the global method set.
route_method_allowed=false
route_method_regexes=(
  '^GET:/baidu/search$'
  '^GET:/baidu/suggest$'
  '^GET:/bing/images$'
  '^GET:/bing/news$'
  '^GET:/bing/search$'
  '^GET:/bing/suggest$'
  '^GET:/bing/videos$'
  '^GET:/brave/images$'
  '^GET:/brave/news$'
  '^GET:/brave/search$'
  '^GET:/brave/suggest$'
  '^GET:/brave/videos$'
  '^GET:/duckduckgo/image$'
  '^GET:/duckduckgo/news$'
  '^GET:/duckduckgo/search$'
  '^GET:/duckduckgo/shopping$'
  '^GET:/duckduckgo/suggest$'
  '^GET:/duckduckgo/video$'
  '^GET:/google/ads-transparency/ad/[^/]+/[^/]+$'
  '^GET:/google/ads-transparency/ads$'
  '^GET:/google/ads-transparency/advertisers/[^/]+$'
  '^GET:/google/ads-transparency/advertisers/search$'
  '^GET:/google/ads-transparency/enums$'
  '^GET:/google/arts/asset/[^/]+$'
  '^GET:/google/arts/search$'
  '^GET:/google/arts/story/[^/]+$'
  '^GET:/google/books/volume/[^/]+$'
  '^GET:/google/flights/search$'
  '^GET:/google/hotels/entity/[^/]+$'
  '^GET:/google/hotels/entity/[^/]+/reviews$'
  '^GET:/google/images/about$'
  '^GET:/google/lens/ai-mode$'
  '^GET:/google/lens/exact$'
  '^GET:/google/lens/languages$'
  '^GET:/google/lens/ocr$'
  '^GET:/google/lens/translate$'
  '^GET:/google/lens/visual$'
  '^GET:/google/news$'
  '^GET:/google/news/topic/[^/]+$'
  '^GET:/google/news/topics$'
  '^GET:/google/ngrams$'
  '^GET:/google/ngrams/corpora$'
  '^GET:/google/scholar/author/[^/]+$'
  '^GET:/google/scholar/search$'
  '^GET:/google/shopping/product$'
  '^GET:/google/suggest$'
  '^GET:/google/translate/languages$'
  '^GET:/google/translate/tts$'
  '^GET:/google/trends/categories$'
  '^GET:/google/trends/enums$'
  '^GET:/google/trends/locations$'
  '^GET:/google/trends/trending$'
  '^GET:/google/videos$'
  '^GET:/qwant/suggest$'
  '^GET:/startpage/suggest$'
  '^GET:/yahoo-search/images$'
  '^GET:/yahoo-search/local$'
  '^GET:/yahoo-search/news$'
  '^GET:/yahoo-search/search$'
  '^GET:/yahoo-search/suggest$'
  '^GET:/yahoo-search/videos$'
  '^GET:/yandex/search$'
  '^GET:/yandex/suggest$'
  '^POST:/google/books/search$'
  '^POST:/google/discussions$'
  '^POST:/google/hotels$'
  '^POST:/google/image$'
  '^POST:/google/news$'
  '^POST:/google/search$'
  '^POST:/google/shopping$'
  '^POST:/google/translate$'
  '^POST:/google/translate/batch$'
  '^POST:/google/trends/explore$'
  '^POST:/google/trends/explore/interest-by-region$'
  '^POST:/google/trends/explore/interest-over-time$'
  '^POST:/google/trends/explore/related-topics$'
  '^POST:/google/trends/explore/rising-queries$'
  '^POST:/google/trends/explore/top-queries$'
  '^POST:/google/trends/trending/detail$'
)
for route_method_regex in ${route_method_regexes[@]+"${route_method_regexes[@]}"}; do
  if [[ "$method:$path" =~ $route_method_regex ]]; then
    route_method_allowed=true
    break
  fi
done
if [ "$route_method_allowed" = false ]; then
  echo "method is not allowed for this serp-keyword-research route" >&2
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

if [ "$method" = "GET" ]; then
  # -G + --data-urlencode URL-encodes each value (so spaces etc. are safe).
  qs=()
  for kv in ${rest[@]+"${rest[@]}"}; do
    [ -n "$kv" ] || continue
    # curl treats both @file and name@file forms as local-file input for
    # --data-urlencode. Reject @ outright so query arguments cannot disclose
    # local files to the Crawlora API.
    case "$kv" in
      *@*) echo "@ is not allowed in query arguments" >&2; exit 2 ;;
    esac
    qs+=(--data-urlencode "$kv")
  done
  # -q must be the first curl option: ignore any user ~/.curlrc so inherited
  # config cannot redirect the request, add uploads, or alter credential use.
  curl -q -fsS -G "${auth[@]}" ${qs[@]+"${qs[@]}"} "${base}${path}"
else
  [ -n "$body" ] || body="${rest[0]:-}"
  [ -n "$body" ] || body='{}'
  # Stream the body on stdin so curl never interprets a user value as its
  # @file shorthand (and cannot read local files supplied in a request body).
  printf '%s' "$body" | curl -q -fsS -X "$method" "${auth[@]}" \
    -H "Content-Type: application/json" --data-binary @- "${base}${path}"
fi
