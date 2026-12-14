#!/usr/bin/env bash
# Fetch public YouTube comments and reply threads via Subtext (pure bash + curl).
#
# Usage:
#   comments.sh <video-url-or-id> [--sort top|newest] [--limit 100]
#               [--format md|json|csv|text] [--replies] [--search TERM]
#               [--cursor CURSOR] [--max-chars N]

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=_common.sh
source "${SCRIPT_DIR}/_common.sh"

usage() {
  cat >&2 <<'EOF'
Usage: comments.sh <video-url-or-id> [options]
  --sort MODE      top (default) or newest
  --limit N        Comments per page, 1-100 (default: 100)
  --format FMT     md (default), json, csv, or text
  --replies        Expand initial replies for up to 10 top threads inline (2 credits)
  --search TERM    Case-insensitive substring filter over returned comments
  --cursor TOKEN   Opaque next_cursor or replies_cursor from a previous response
  --max-chars N    Character cap (100-500000) to bound LLM context
EOF
}

if [ $# -lt 1 ] || [ "$1" = "-h" ] || [ "$1" = "--help" ]; then
  usage
  exit "$([ $# -ge 1 ] && echo 0 || echo 2)"
fi

VIDEO="$1"; shift
SORT="top"
LIMIT="100"
FORMAT="md"
REPLIES="false"
SEARCH=""
CURSOR=""
MAX_CHARS=""

while [ $# -gt 0 ]; do
  case "$1" in
    --sort)      SORT="${2:?missing --sort}"; shift 2 ;;
    --limit)     LIMIT="${2:?missing --limit}"; shift 2 ;;
    --format)    FORMAT="${2:?missing --format}"; shift 2 ;;
    --replies)   REPLIES="true"; shift ;;
    --search)    SEARCH="${2:?missing --search}"; shift 2 ;;
    --cursor)    CURSOR="${2:?missing --cursor}"; shift 2 ;;
    --max-chars) MAX_CHARS="${2:?missing --max-chars}"; shift 2 ;;
    -h|--help)   usage; exit 0 ;;
    *)           echo "subtext: unknown argument: $1" >&2; usage; exit 2 ;;
  esac
done

ARGS=(
  --data-urlencode "video=${VIDEO}"
  --data-urlencode "sort=${SORT}"
  --data-urlencode "limit=${LIMIT}"
  --data-urlencode "format=${FORMAT}"
)
[ "$REPLIES" = "true" ] && ARGS+=(--data-urlencode "include_replies=true")
[ -n "$SEARCH" ] && ARGS+=(--data-urlencode "search=${SEARCH}")
[ -n "$CURSOR" ] && ARGS+=(--data-urlencode "cursor=${CURSOR}")
[ -n "$MAX_CHARS" ] && ARGS+=(--data-urlencode "max_chars=${MAX_CHARS}")

subtext_get "comments" "1" "${ARGS[@]}"
