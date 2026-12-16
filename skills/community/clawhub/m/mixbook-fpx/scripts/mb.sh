#!/usr/bin/env bash
# Read a Mixbook account with curl. Read-only: it sends only the requests below.
#   mb.sh login                      keep the sign-in from an `fpx session` reply on stdin
#   mb.sh books|themes|projects|photos|orders|cart
#   mb.sh pages <project id>
set -euo pipefail
umask 077
store="${MIXBOOK_FPX_HOME:-$HOME/.mixbook-fpx}"
header="$store/cookie-header" # passed to curl as a file, so the sign-in never shows in the process list

need() { [ -s "$header" ] || { echo "mb.sh: not signed in. Run: fpx session -p mixbook | mb.sh login" >&2; exit 2; }; }

send() { # send <url> [curl arguments]: prints the reply; an HTTP error exits 4
  local url="$1" out code
  shift
  out=$(curl -sS --max-time 60 -H "@$header" -H 'Accept: application/json' -w '\n%{http_code}' "$@" "$url") || exit 3
  code="${out##*$'\n'}"
  if [ "$code" != 200 ]; then
    echo "mb.sh: Mixbook answered HTTP $code. A 401 or 403 means the sign-in has ended: run login again." >&2
    exit 4
  fi
  printf '%s\n' "${out%$'\n'*}"
}

gql() { # gql <query> [variables as JSON]: prints .data; a GraphQL error exits 4
  local reply
  reply=$(send https://www.mixbook.com/graphql -H 'Content-Type: application/json' \
    --data "$(jq -nc --arg q "$1" --argjson v "${2:-"{}"}" '{query: $q, variables: $v}')")
  if jq -e '.errors' <<<"$reply" >/dev/null; then jq -r '.errors[].message' <<<"$reply" >&2; exit 4; fi
  jq '.data' <<<"$reply"
}

rest() { send "https://www.mixbook.com/api/v2/$1" | jq '.data'; }

case "${1:-}" in
  login)
    mkdir -p "$store"
    pair=$(jq -r '[.. | strings | select(test("(^|; ?)remember_me="))][0] // "" | split("; ?"; null)
      | map(select(test("^(remember_me|session_version)="))) | if length == 2 then join("; ") else "" end')
    [ -n "$pair" ] || { echo 'mb.sh: no "Remember me" sign-in in that reply' >&2; exit 2; }
    printf 'cookie: %s\n' "$pair" >"$header"
    echo "Signed in. Kept in $header" >&2 ;;
  books) need; gql '{ products { books { id isAvailable isOutOfStock bookType basePriceCents basePricePageCount extraPagePriceCents minPageCount maxPageCount productGroupId cover { name } size { width height } paperType { marketingName } } } }' ;;
  themes) need; gql '{ themes { id name templates { id pageCount frontCoverUrl bestSellersRank tagGroupIds productGroupId photoCount } } tagGroups { books { id name } } }' ;;
  projects) need; gql '{ myProjects(filter: ALL, order: MODIFIED_AT) { id name coverUrl baseType createdAt modifiedAt isArchived isOrdered projectPhotosCount } }' ;;
  photos) need; gql '{ myPhotos(input: { offset: 0, limit: 100 }) { id name createdAt takenAt urls { small } } }' ;;
  orders) need; gql '{ me { orders { id createdAt deliveredAt deliveryExpectedAt totalPriceCents isCancelled } } }' ;;
  cart) need; rest my/cart/show ;;
  pages)
    [[ "${2:-}" =~ ^[0-9]+$ ]] || { echo 'mb.sh: pages needs a project id' >&2; exit 2; }
    need; rest "my/projects/$2/content" ;;
  *) sed -n '2,6s/^# \{0,1\}//p' "$0" >&2; exit 2 ;;
esac
